# Green Rent

car renting system

## To Run

1. Need To install `python 3.7` or Higher Version
2. pip install -r requirements.txt
3. run `app.py` file
4. Navigate to `http://localhost:5000/`


## Settings

- Set the `SECRET_KEY` environment variable to keep users logged in when the server restarts.
- To open the admin page (`/admin`), sign up normally, then run `flask make-admin your@email.com` and log in again.

## Tests

`python -m unittest test_app` (uses a temporary database)
