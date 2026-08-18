# Chronomind-AI
An active, semantic brain for your calendar that considers travel windows and energy caps before planning daily meetings and tasks, making the chaotic days much more manageable.

# Next steps
The vision for Chronomind is a fully privatized and digitally secure offline secretary that keeps your data only on your device, only accessing the internet to conduct research or make schedule changes. The end goal is an app that runs on your phone and plans out your day for you, without sharing any of your personal data online.

# How to Run the App

## 1. Clone the Repository & Set Up Environment
```
git clone <YOUR-GITHUB-REPO-URL>
cd <YOUR-REPO-FOLDER>
```

### Create and activate virtual environment
```
python -m venv venv
```

### On macOS/Linux:
```
source venv/bin/activate
```

### On Windows:
```
venv\Scripts\activate
```

### Install dependencies
```
pip install -r requirements.txt
```

## 2. Configure Environment Variables
Create a `.env` file in the root directory with your AWS and CockroachDB credentials:

```
ACCESS_KEY=your_aws_access_key
SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=your_aws_region (i.e. ap-northeast-1)
CONNECTION_URI=your_cockroachdb_connection_uri
```

## 3. Launch the App
reflex run

*Reflex will automatically initialize the frontend build on its first run and open the application at http://localhost:3000.*



