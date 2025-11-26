# Job Board Web Portal

A Flask-based job board application with user authentication, CRUD operations, and external API integrations.

## Features

- User registration and authentication
- Add, edit, and delete job postings
- View job listings 
- Filter jobs by category (IT, Design, Marketing, etc.)
- User profiles with image upload
- External API integrations:
  - Currency converter
  - Job listings from external source
- Secure forms with CSRF protection
- Password hashing
- Flash messages for user feedback
- Error handling (404, 500)
- Logging system
- Unit tests



## Project Structure

- `app.py` - Main application file with routes
- `models.py` - Database models
- `db.py` - Database initialization
- `forms.py` - WTForms forms
- `tests.py` - Unit tests
- `templates/` - Jinja2 templates
- `static/` - Static files (CSS, uploads)
- `logs/` - Application logs

## Default User

On first run, you can register a new user through the registration page.

## API Integrations

1. **Currency Converter API** - Integrated directly into job cards and job detail pages for real-time salary conversion
2. **External Jobs API** - Browse job listings from Adzuna API with search and location filters

## Security Features

- CSRF protection on all forms
- Password hashing with Werkzeug
- Login required decorators
- Authorization checks for edit operations

## Logging

Application logs are stored in two separate files:

### logs/app.log (Application Events)
- User registration
- Successful and failed login attempts
- User logout events
- Job creation, updates, and deletions
- Profile updates
- Password changes
- API request errors
- Server errors

### logs/tests.log (Test Results)
- Test suite execution start/end
- Individual test results
- Test pass/fail status
- Detailed test information
