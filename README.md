# 🌍 TerraFi

**Your Wallet. Your Planet. Your Future.**

Welcome to the next generation of banking. Traditional finance apps tell you where your money went yesterday. **TerraFi** shows you where your money—and your environmental impact—is going tomorrow. 

We’ve reimagined the banking experience to effortlessly blend your financial health with your carbon footprint. By turning passive tracking into proactive guidance, TerraFi empowers you to make smarter, greener choices that reward both your wallet and the planet.

---

### ✨ Why You'll Love It

* **🔮 Look Into the Future**  
  No more end-of-month surprises. Our **30-Day Forecast** predicts your upcoming balance and ESG score trajectory based on your habits, helping you secure the best loan and savings rates before the month even ends.

* **💡 Smart Green Swaps**  
  Meet your new AI financial co-pilot. When you shop, our **Recommender Engine** instantly suggests localized, eco-friendly alternatives. Swap your fast-fashion purchase for a sustainable brand, and watch your reward points multiply!

* **🌱 Grow Your Rewards**  
  Every green choice earns you points. Watch your virtual TerraFi Tree flourish as your score rises, unlocking exclusive Tier-1 interest rates and premium financial perks.

*Making a difference shouldn't cost you extra—it should pay off.*

---

### 🚀 Experience it Live

Ready to see the future of green fintech in action? Try the interactive prototype here:

**👉 [Launch the TerraFi Live Demo](https://esg-banking.lovable.app) (Only the frontend--no ML)**

OR 

## 💻 Run Locally with ML intergration

### Prerequisites
- Node.js and npm
- Python 3.12
- Git

### 1. Clone the repository

```bash
git clone https://github.com/NickDelig/TerraFi.git
cd TerraFi
```

### 2. Install frontend dependencies

```bash
npm install
```

### 3. Set up the Python environment

```bash
python -m venv .venv
```

Activate the virtual environment:

**Git Bash (Windows):**
```bash
source .venv/Scripts/activate
```

**PowerShell (Windows):**
```powershell
.\.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
python -m pip install -r api/requirements.txt
```

### 4. Start the application

TerraFi requires two terminal sessions when running locally.

**Terminal 1 — FastAPI backend**

Activate the Python virtual environment and run:

```bash
python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

The API will be available at:
- API: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs

**Terminal 2 — React frontend**

From the project directory, run:

```bash
cd TerraFi
npm run dev
```

Open the local URL displayed in the terminal (e.g. http://localhost:8080).

Both terminals must remain running for the ML-powered Smart Swaps functionality to work.

## Read about the Machine Learning and datasets in Docs folder!

## Built with

- TanStack Start
- TypeScript
- React
- Tailwind CSS
