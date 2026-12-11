@echo off
echo ============================================
echo Smart Glasses - PC-Only AI Prototype
echo ============================================
echo.
echo Step 1: Check Python version (>= 3.9 recommended)
python --version
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Python not found. Install from python.org and re-run.
    pause
    exit /b 1
)
echo.
echo Step 2: Install dependencies (open a new terminal for the pip install to finish)
pip install -r requirements.txt
echo.
echo Step 3: Prepare dataset structure
python dataset_utils.py
echo.
echo Step 4: Collect samples (webcam + label assignment)
streamlit run dataset_ui.py
echo.
echo Step 5: Train the model
python train.py
echo.
echo Step 6: Run the Streamlit app
streamlit run app.py
echo.
echo Step 7: (optional) Run the FastAPI server
python server.py
pause