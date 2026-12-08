# Intelligent Donation Matching and Resource Distribution System

A web platform that connects donors with NGOs and community organisations based on item type,
quantity, location and urgency. It combines AI/ML matching, a chatbot, RPA (UiPath) and a database.

## Team
| Anuj Shetty | 4SO24CB006 | 
| Ashitha Koloth Shashidhar | 4SO24CB007 |
| Ashton Nishan Fernandes | 4SO24CB008 | 
| Ashwitha Monalisa Dsouza | 4SO24CB009 | 

## Modules
| 1 | Database, registration and item entry | `db.py`, `seed.py`, account and item routes in `app.py`, login/dashboard/browse in `static/index.html` |
| 2 | AI/ML matching and allocation | `matcher.py`, match routes in `app.py`, Matches page |
| 3 | Chatbot | `chatbot.py`, `/api/chat`, chat widget |
| 4 | RPA (UiPath), reports and admin | `rpa.py`, `uipath/DonationNotifier`, `/api/rpa/*`, Admin and Home pages |

## Workflow
1. User registration (donor or recipient organisation)
2. Donor adds items; recipient adds requirements (with urgency)
3. Chatbot guides data entry and answers basic questions
4. AI/ML matching scores donor/recipient pairs
5. Match verification and allocation (confirm or reject)
6. RPA generates reports, sends notifications and updates statuses
7. Both sides receive the information to coordinate the donation

## Technologies
- **Backend:** Python, Flask
- **Database:** SQLite
- **AI/ML:** scikit-learn (TF-IDF, cosine similarity, Logistic Regression for chatbot intents)
- **RPA:** UiPath Studio (Community) calling secured REST endpoints
- **Frontend:** HTML, CSS, JavaScript (single page, no framework)

## How matching works
For each donor/recipient pair in the same category:

`score = 0.40 * text similarity + 0.20 * quantity fit + 0.25 * distance + 0.15 * urgency`

- Text similarity: TF-IDF on character n-grams with cosine similarity
- Distance: haversine distance between city coordinates
- Pairs scoring below 0.45 are dropped; the rest are suggested and confirmed by a user or admin

## Setup (Windows)
1. Install Python 3.10 or newer.
2. In a terminal inside the project folder:
```
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python seed.py
```
3. Start the server:
```
set RPA_API_KEY=mykey123
set USE_UIPATH=1
python app.py
```
4. Open http://127.0.0.1:5000

`seed.py` creates demo accounts. Run it only once. Login uses email only:
- Admin: `admin@demo.com`
- Donor: `ravi@demo.com`
- NGO: `hope@demo.com`

## UiPath bot
Folder: `uipath/DonationNotifier`. Open `project.json` in UiPath Studio (Community).
It runs matching, fetches pending notifications, dispatches each one, marks it as sent, then generates
`reports/uipath_report_*.csv` and `reports/uipath_summary_*.txt`.
Make sure Flask is running with the same `RPA_API_KEY` as in the bot.

If Windows blocks UiPath-generated files (error 0x800711C7), check Windows Security,
App and browser control, Smart App Control.

If `USE_UIPATH` is not set, a Python scheduler runs the same automation every 5 minutes instead.

## Main API endpoints
`/api/register`, `/api/login`, `/api/donations`, `/api/requests`, `/api/matches`,
`/api/matches/<id>/confirm|reject`, `/api/notifications`, `/api/chat`, `/api/stats`,
`/api/admin/<task>`, `/api/rpa/*` (API key required)

## Limitations and future work
- Login is email-only (no passwords); add password hashing and sessions
- Matching is an unsupervised recommender; it can be trained once confirmed/rejected match data exists
- Location is limited to a fixed list of cities; add geocoding
- Notifications are in-app and processed by the bot; add real email/SMS delivery
- UiPath runs on demand; scheduling via Orchestrator is possible

## Screenshots
See `docs/screenshots/`.