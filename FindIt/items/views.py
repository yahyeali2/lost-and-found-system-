
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import FoundItemForm, ItemStatusForm, LostItemForm
from .models import Category, Item


def home(request):
    """Homepage with recently reported approved items."""
    recent_items = Item.objects.filter(is_approved=True).select_related('category')[:4]
    total_reports = Item.objects.filter(is_approved=True).count()
    open_items = Item.objects.filter(is_approved=True, status='Open').count()
    resolved_items = Item.objects.filter(is_approved=True, status='Resolved').count()
    lost_items = Item.objects.filter(is_approved=True, report_type='Lost').count()
    found_items = Item.objects.filter(is_approved=True, report_type='Found').count()
    return render(request, 'index.html', {
        'recent_items': recent_items,
        'total_reports': total_reports,
        'open_items': open_items,
        'resolved_items': resolved_items,
        'lost_items': lost_items,
        'found_items': found_items,
        'nav_active': 'home',
    })


def browse_items(request):
    """Browse/search/filter real item records."""
    items = Item.objects.filter(is_approved=True).select_related('category', 'reported_by')

    query = (request.GET.get('q') or '').strip()
    category = (request.GET.get('category') or '').strip()
    report_type = (request.GET.get('type') or '').strip()
    status = (request.GET.get('status') or '').strip()

    if query:
        items = items.filter(
            Q(item_name__icontains=query)
            | Q(location__icontains=query)
            | Q(category__category_name__icontains=query)
        )
    if category:
        items = items.filter(category__category_name=category)
    if report_type in ('Lost', 'Found'):
        items = items.filter(report_type=report_type)
    if status in ('Open', 'Claimed', 'Resolved'):
        items = items.filter(status=status)

    paginator = Paginator(items, 8)  # 8 cards per page
    page_obj = paginator.get_page(request.GET.get('page'))

    # Preserve filters in pagination links.
    params = request.GET.copy()
    params.pop('page', None)
    querystring = params.urlencode()

    context = {
        'page_obj': page_obj,
        'items': page_obj.object_list,
        'categories': Category.objects.all(),
        'query': query,
        'selected_category': category,
        'selected_type': report_type,
        'selected_status': status,
        'querystring': querystring,
        'total_count': paginator.count,
        'nav_active': 'browse',
    }
    return render(request, 'browse.html', context)


def item_detail(request, pk):
    """Show one item by primary key."""
    item = get_object_or_404(Item.objects.select_related('category', 'reported_by'), pk=pk, is_approved=True)
    similar_items = (
        Item.objects.filter(is_approved=True, status='Open')
        .exclude(pk=item.pk)
        .filter(Q(category=item.category) | Q(report_type=item.report_type))
        .select_related('category')[:3]
    )
    return render(request, 'item_details.html', {
        'item': item,
        'similar_items': similar_items,
        'nav_active': 'browse',
    })


@login_required
def report_lost(request):
    """Create a Lost report."""
    if request.method == 'POST':
        form = LostItemForm(request.POST, request.FILES, report_type='Lost')
        if form.is_valid():
            item = form.save(commit=False)
            item.report_type = 'Lost'
            item.status = 'Open'
            item.reported_by = request.user
            item.date_found = None
            item.full_clean()
            item.save()
            messages.success(request, 'Your lost item report was submitted successfully.')
            return redirect('my_reports')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = LostItemForm(report_type='Lost', initial={'email': request.user.email})
    return render(request, 'report_lost.html', {'form': form, 'nav_active': 'report_lost', 'mode': 'create'})


@login_required
def report_found(request):
    """Create a Found report."""
    if request.method == 'POST':
        form = FoundItemForm(request.POST, request.FILES, report_type='Found')
        if form.is_valid():
            item = form.save(commit=False)
            item.report_type = 'Found'
            item.status = 'Open'
            item.reported_by = request.user
            item.date_lost = None
            item.full_clean()
            item.save()
            messages.success(request, 'Your found item report was submitted successfully.')
            return redirect('my_reports')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = FoundItemForm(report_type='Found', initial={'email': request.user.email})
    return render(request, 'report_found.html', {'form': form, 'nav_active': 'report_found', 'mode': 'create'})


@login_required
def my_reports(request):
    """List the logged-in user's own reports."""
    reports = Item.objects.filter(reported_by=request.user).select_related('category')

    report_type = (request.GET.get('type') or '').strip()
    status = (request.GET.get('status') or '').strip()
    if report_type in ('Lost', 'Found'):
        reports = reports.filter(report_type=report_type)
    if status in ('Open', 'Claimed', 'Resolved'):
        reports = reports.filter(status=status)

    context = {
        'reports': reports,
        'total_count': Item.objects.filter(reported_by=request.user).count(),
        'open_count': Item.objects.filter(reported_by=request.user, status='Open').count(),
        'claimed_count': Item.objects.filter(reported_by=request.user, status='Claimed').count(),
        'resolved_count': Item.objects.filter(reported_by=request.user, status='Resolved').count(),
        'selected_type': report_type,
        'selected_status': status,
        'nav_active': 'my_reports',
    }
    return render(request, 'my_reports.html', context)


@login_required
def edit_item(request, pk):
    """Edit an existing report (owner only)."""
    item = get_object_or_404(Item, pk=pk)
    if item.reported_by != request.user:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("You do not have permission to edit this report.")

    FormClass = LostItemForm if item.report_type == 'Lost' else FoundItemForm
    template = 'report_lost.html' if item.report_type == 'Lost' else 'report_found.html'

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES, instance=item, report_type=item.report_type)
        if form.is_valid():
            updated = form.save(commit=False)
            # Preserve ownership and report type (never trust posted values for these).
            updated.reported_by = item.reported_by
            updated.report_type = item.report_type
            updated.status = item.status  # status changed via separate action
            if item.report_type == 'Lost':
                updated.date_found = None
            else:
                updated.date_lost = None
            # If no new image uploaded, Django keeps the existing one automatically.
            updated.full_clean()
            updated.save()
            messages.success(request, 'Your report was updated successfully.')
            return redirect('my_reports')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = FormClass(instance=item, report_type=item.report_type)

    return render(request, template, {
        'form': form,
        'item': item,
        'categories': Category.objects.all(),
        'mode': 'edit',
        'nav_active': 'my_reports',
    })


@login_required
@require_GET
def delete_confirm(request, pk):
    """Show a confirmation page before deleting (GET only)."""
    from django.core.exceptions import PermissionDenied

    item = get_object_or_404(Item, pk=pk)
    if item.reported_by != request.user:
        raise PermissionDenied("You do not have permission to delete this report.")

    return render(request, 'delete_confirm.html', {'item': item, 'nav_active': 'my_reports'})


@login_required
@require_POST
def delete_item(request, pk):
    """Delete a report (owner only, POST + CSRF)."""
    from django.core.exceptions import PermissionDenied

    item = get_object_or_404(Item, pk=pk)
    if item.reported_by != request.user:
        raise PermissionDenied("You do not have permission to delete this report.")
    item.delete()
    messages.success(request, 'The report was deleted.')
    return redirect('my_reports')


@login_required
@require_POST
def update_item_status(request, pk):
    """Update status for owner's report (POST only)."""
    item = get_object_or_404(Item, pk=pk)
    if item.reported_by != request.user:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("You do not have permission to update this report.")
    form = ItemStatusForm(request.POST, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, f'Status updated to {item.status}.')
    else:
        messages.error(request, 'Invalid status selection.')
    return redirect('my_reports')
