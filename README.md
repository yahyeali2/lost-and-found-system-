# FindIt — University Lost and Found System

A static frontend for a university Lost and Found system, built with **HTML5 and CSS3 only** (no JavaScript, frameworks, or backend code). A Python/Django backend can be added later without changing the static design.

## Project structure

```
.
├── .gitignore          # Excludes .env, passwords/keys, venv, Django DB, media, etc.
├── netlify.toml        # Tells Netlify to publish only the FindIt folder
├── README.md
└── FindIt/
    ├── index.html          # Home
    ├── login.html          # Log in
    ├── register.html       # Create account
    ├── report_lost.html    # Report a lost item (POST, multipart/form-data)
    ├── report_found.html   # Report a found item (POST, multipart/form-data)
    ├── browse.html         # Browse, search, and filter items
    ├── item_details.html   # Item details and approved contact info
    ├── my_reports.html     # User's reports with status badges
    ├── css/style.css       # Shared stylesheet
    └── images/             # Logo, hero, and sample item SVG illustrations
```

## Notes

- All links and asset paths are relative (`css/style.css`, `images/logo.svg`, `browse.html`), so the site works locally and on Netlify without path changes.
- Report Type (`Lost` / `Found`) is separate from Item Status (`Open` / `Claimed` / `Resolved`).
- Every page has HTML comments marking the header, main content, and footer, plus notes for moving the shared layout into `templates/base.html` when Django is added.
- Forms use `method="post"` (report forms also use `enctype="multipart/form-data"`) for Django compatibility. On static hosting they display the frontend only; saving data requires the backend.
- No JavaScript or build step is required.

## Deploy to Netlify

Connect this repository on https://app.netlify.com (Add new site → Import an existing project → GitHub). Keep **Build command** empty; `netlify.toml` sets **Publish directory** to `FindIt`.
