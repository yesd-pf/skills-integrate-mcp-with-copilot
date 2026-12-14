# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teachers can sign in to register or unregister students
- Students can browse activities and participant lists without signing in

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Create a teacher account. The password is prompted securely and stored as a salted PBKDF2 hash in `teachers.json`:

   ```
   python -m src.auth add-teacher teacher1
   ```

3. Start the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

For deployments, set `SESSION_SECRET` to a persistent random value of at least 32 characters and set `SESSION_COOKIE_SECURE=true` when serving over HTTPS. If no session secret is configured, a random development-only value is generated at startup and sessions will expire when the app restarts.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/auth/login`                                                      | Sign in as a teacher and receive an HttpOnly session cookie          |
| GET    | `/auth/me`                                                         | Check the current teacher session                                   |
| POST   | `/auth/logout`                                                     | Sign out the current teacher                                        |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher registers a student for an activity                         |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher unregisters a student                                       |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

Activity and participant data is stored in memory, so it resets when the server restarts. Teacher credentials are kept separately in the local, git-ignored `teachers.json` file.
