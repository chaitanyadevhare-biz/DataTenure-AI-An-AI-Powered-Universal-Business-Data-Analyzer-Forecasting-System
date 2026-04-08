from fastapi import FastAPI, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import shutil
import os
import pandas as pd
import numpy as np
import re

from database import SessionLocal, engine, Base
import models

app = FastAPI()

# ================================
# 🔥 ADD THIS (DO NOT MODIFY ANYTHING ELSE)
# ================================
def convert_numpy(obj):
    if isinstance(obj, dict):
        return {k: convert_numpy(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy(i) for i in obj]
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    else:
        return obj

# ================================
# CORS
# ================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

UPLOAD_DIR = "uploads"
CLEAN_DIR = "cleaned"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CLEAN_DIR, exist_ok=True)


# ================================
# DB Dependency
# ================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def home():
    return {"message": "Backend running 🚀"}


# ================================
# SCHEMA DETECTION
# ================================
def detect_schema(df):
    schema = {}
    for col in df.columns:
        dtype = str(df[col].dtype)

        if "int" in dtype or "float" in dtype:
            schema[col] = "numeric"
        elif "datetime" in dtype:
            schema[col] = "datetime"
        else:
            schema[col] = "categorical"

    return schema


# ================================
# ADVANCED DEPARTMENT DETECTION
# ================================
def detect_department(df):
    columns = [col.lower() for col in df.columns]

    keywords = {
        "Sales": ["sales", "revenue", "order", "customer", "product", "qty"],
        "Finance": ["profit", "loss", "expense", "income", "balance", "tax"],
        "HR": ["employee", "salary", "attendance", "joining", "leave"],
        "Marketing": ["campaign", "ads", "click", "leads", "conversion"],
        "Operations": ["inventory", "stock", "logistics", "supply", "warehouse"],
        "IT": ["system", "server", "bug", "ticket", "error"]
    }

    scores = {}
    total_matches = 0

    for dept, keys in keywords.items():
        score = 0
        for col in columns:
            for key in keys:
                if key in col:
                    score += 1
        scores[dept] = score
        total_matches += score

    if total_matches == 0:
        return {
            "detected_departments": [],
            "confidence": {},
            "dominant_department": "Unknown",
            "message": "No department patterns detected"
        }

    confidence = {
        dept: round((score / total_matches) * 100, 2)
        for dept, score in scores.items() if score > 0
    }

    sorted_depts = sorted(confidence.items(), key=lambda x: x[1], reverse=True)
    dominant = sorted_depts[0][0]

    return {
        "detected_departments": [dept for dept, _ in sorted_depts],
        "confidence": confidence,
        "dominant_department": dominant,
        "message": "Multi-department detection complete"
    }


# ================================
# EXTRA CLEANING UTILITIES (ADDED)
# ================================
def clean_salary(val):
    try:
        if isinstance(val, str):
            val = val.replace(",", "").replace("$", "").replace(" ", "")
            if "-" in val:
                val = val.replace("-", "")
        return float(val)
    except:
        return np.nan


def validate_email(email):
    if not isinstance(email, str):
        return np.nan
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return email if re.match(pattern, email) else np.nan


def normalize_department(val):
    if not isinstance(val, str):
        return "unknown"

    val = val.strip().lower()

    mapping = {
        "sales": ["sales", "s@les", "sales#", "sale"],
        "hr": ["hr", "human resource", "human_resources"],
        "finance": ["finance", "fin", "accounts"],
        "it": ["it", "tech", "technology"]
    }

    for key, values in mapping.items():
        if val in values:
            return key

    return val


def fix_score(val):
    try:
        val = float(val)
        if val < 1:
            return 1
        if val > 10:
            return 10
        return val
    except:
        return np.nan


# ================================
# 🚀 ADVANCED CLEANING ENGINE + REPORT
# ================================
def clean_data(df):
    report = {
        "original_rows": df.shape[0],
        "original_columns": df.shape[1],
        "rows_removed": 0,
        "columns_removed": 0,
        "duplicates_removed": 0,
        "missing_values_fixed": 0,
        "outliers_capped": 0
    }

    # COLUMN STANDARDIZATION
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    # REMOVE BAD COLUMNS
    for col in list(df.columns):
        missing_ratio = df[col].isnull().mean()
        if missing_ratio > 0.8 or df[col].nunique() <= 1:
            df.drop(columns=[col], inplace=True)
            report["columns_removed"] += 1

    # REMOVE BAD ROWS
    before_rows = df.shape[0]
    df = df[df.isnull().mean(axis=1) <= 0.5]
    report["rows_removed"] = before_rows - df.shape[0]

    # TYPE FIX
    for col in df.columns:
        try:
            df[col] = pd.to_numeric(df[col])
        except:
            pass

    # DATE FIX
    for col in df.columns:
        if "date" in col:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # MISSING VALUES
    for col in df.columns:
        missing = df[col].isnull().sum()
        if missing > 0:
            report["missing_values_fixed"] += int(missing)

            if df[col].dtype in ["int64", "float64"]:
                df[col] = df[col].fillna(df[col].median())
            else:
                if "name" in col:
                    df[col] = df[col].fillna("unknown")
                else:
                    df[col] = df[col].fillna(
                        df[col].mode()[0] if not df[col].mode().empty else "unknown"
                        
                    )

    # TEXT CLEANING
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].astype(str).str.strip().str.lower()

            # ================================
    # 🔥 ADVANCED INDUSTRY CLEANING (ADD BELOW TEXT CLEANING)
    # ================================

    # EMAIL CLEANING
    for col in df.columns:
        if "email" in col:
            df[col] = df[col].astype(str).str.strip().str.lower()

            invalid_email_mask = ~df[col].str.contains(r'^[\w\.-]+@[\w\.-]+\.\w+$', na=False)
            report["missing_values_fixed"] += int(invalid_email_mask.sum())

            df.loc[invalid_email_mask, col] = "unknown@example.com"

    # SALARY CLEANING
    for col in df.columns:
        if "salary" in col:
            df[col] = pd.to_numeric(df[col], errors="coerce")

            negative_mask = df[col] < 0
            report["missing_values_fixed"] += int(negative_mask.sum())
            df.loc[negative_mask, col] = np.nan

            zero_mask = df[col] == 0
            report["missing_values_fixed"] += int(zero_mask.sum())
            df.loc[zero_mask, col] = np.nan

    # PERFORMANCE SCORE FIX (1–10 RANGE)
    for col in df.columns:
        if "score" in col:
            df[col] = pd.to_numeric(df[col], errors="coerce")

            invalid_score = (df[col] < 1) | (df[col] > 10)
            report["missing_values_fixed"] += int(invalid_score.sum())

            df.loc[invalid_score, col] = np.nan

    # DATE VALIDATION
    for col in df.columns:
        if "date" in col:
            df[col] = pd.to_datetime(df[col], errors="coerce")

            future_mask = df[col] > pd.Timestamp.today()
            past_mask = df[col] < pd.Timestamp("2000-01-01")

            report["missing_values_fixed"] += int(future_mask.sum() + past_mask.sum())

            df.loc[future_mask | past_mask, col] = pd.NaT

    # NAME CLEANING
    for col in df.columns:
        if "name" in col:
            df[col] = df[col].astype(str).str.replace(r'[^a-zA-Z ]', '', regex=True)

            blank_mask = df[col].str.strip() == ""
            report["missing_values_fixed"] += int(blank_mask.sum())

            df.loc[blank_mask, col] = "unknown"

    # DEPARTMENT STANDARDIZATION
    for col in df.columns:
        if "department" in col:
            df[col] = df[col].astype(str).str.lower().str.strip()

            df[col] = df[col].replace({
                "hr": "HR",
                "human resource": "HR",
                "it": "IT",
                "tech": "IT",
                "sales#": "Sales",
                "s@les": "Sales",
                "finance": "Finance"
            })

    # DUPLICATES
    before_dup = df.shape[0]
    if "employee_id" in df.columns:
        df = df.drop_duplicates(subset=["employee_id"])
    else:
        df = df.drop_duplicates()
    report["duplicates_removed"] = before_dup - df.shape[0]

    # OUTLIERS (IQR CAPPING)
    for col in df.select_dtypes(include=["int64", "float64"]).columns:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1

        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR

        outliers = ((df[col] < lower) | (df[col] > upper)).sum()
        report["outliers_capped"] += int(outliers)

        df[col] = np.clip(df[col], lower, upper)

    # ================================
    # 🚀 EXTRA ADVANCED CLEANING (ADDED)
    # ================================
    extra_fixes = {
        "invalid_emails_fixed": 0,
        "salary_converted": 0,
        "department_normalized": 0,
        "score_fixed": 0
    }

    for col in df.columns:

        if "email" in col:
            before = df[col].isna().sum()
            df[col] = df[col].apply(validate_email)
            after = df[col].isna().sum()
            extra_fixes["invalid_emails_fixed"] += (after - before)

        if "salary" in col:
            before = df[col].isna().sum()
            df[col] = df[col].apply(clean_salary)
            after = df[col].isna().sum()
            extra_fixes["salary_converted"] += (after - before)

        if "department" in col:
            df[col] = df[col].apply(normalize_department)
            extra_fixes["department_normalized"] += len(df)

        if "score" in col:
            df[col] = df[col].apply(fix_score)
            extra_fixes["score_fixed"] += len(df)

    remaining_nulls = df.isnull().sum().sum()
    total_cells_after = df.shape[0] * df.shape[1]

    if total_cells_after > 0:
        quality_score = round(((total_cells_after - remaining_nulls) / total_cells_after) * 100, 2)
    else:
        quality_score = 100

    report["advanced_fixes"] = extra_fixes
    report["analysis_ready_percentage"] = quality_score

    # FINAL METRICS
    report["final_rows"] = df.shape[0]
    report["final_columns"] = df.shape[1]

    total_cells = report["original_rows"] * report["original_columns"]

    dirty_score = (
        report["rows_removed"]
        + report["columns_removed"]
        + report["duplicates_removed"]
        + report["missing_values_fixed"]
        + report["outliers_capped"]
    )

    report["dirty_data_percentage"] = round((dirty_score / total_cells) * 100, 2)
    report["clean_data_percentage"] = round(100 - report["dirty_data_percentage"], 2)

        # FIX NUMPY TYPES FOR FASTAPI
    for key in report:
        if isinstance(report[key], (np.integer, np.int64)):
            report[key] = int(report[key])
        if isinstance(report[key], (np.floating, np.float64)):
            report[key] = float(report[key])

    return df, report


# ================================
# READ FILE
# ================================
def read_file(file_path):
    if file_path.endswith(".csv"):
        return pd.read_csv(file_path, encoding="latin1")
    else:
        return pd.read_excel(file_path)


# ================================
# UPLOAD API
# ================================
@app.post("/upload")
def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        df = read_file(file_path)
    except Exception as e:
        return {"error": str(e)}

    schema = detect_schema(df)

    new_dataset = models.Dataset(
        filename=file.filename,
        filepath=file_path,
        schema=schema
    )

    db.add(new_dataset)
    db.commit()
    db.refresh(new_dataset)

    return {"id": new_dataset.id, "message": "uploaded"}


# ================================
# CLEAN API (UPDATED WITH REPORT)
# ================================
@app.post("/clean/{dataset_id}")
def clean_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()

    if not dataset:
        return {"error": "Dataset not found"}

    df = read_file(dataset.filepath)

    df, report = clean_data(df)

    cleaned_path = os.path.join(CLEAN_DIR, f"cleaned_{dataset.filename}")

    if dataset.filepath.endswith(".csv"):
        df.to_csv(cleaned_path, index=False)
    else:
        df.to_excel(cleaned_path, index=False)

    dataset.cleaned_filepath = cleaned_path
    db.commit()

    report = convert_numpy(report)

    return {
        "message": "cleaned",
        "report": report
    }


# ================================
# DATASETS LIST
# ================================
@app.get("/datasets")
def get_datasets(db: Session = Depends(get_db)):
    datasets = db.query(models.Dataset).all()
    return [{"id": d.id, "filename": d.filename} for d in datasets]


# ================================
# PREVIEW API
# ================================
@app.get("/preview/{dataset_id}")
def preview(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()

    if not dataset:
        return {"error": "Dataset not found"}

    file_path = dataset.cleaned_filepath if dataset.cleaned_filepath else dataset.filepath

    df = read_file(file_path)
    df = df.replace([np.nan, np.inf, -np.inf], None)

    return {
        "columns": df.columns.tolist(),
        "data": df.head(10).to_dict(orient="records")
    }


# ================================
# COMPARE API
# ================================
@app.get("/compare/{dataset_id}")
def compare_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()

    if not dataset:
        return {"error": "Dataset not found"}

    if not dataset.cleaned_filepath:
        return {"error": "Please clean dataset first"}

    df_original = read_file(dataset.filepath)
    df_cleaned = read_file(dataset.cleaned_filepath)

    df_original = df_original.replace([np.nan, np.inf, -np.inf], None)
    df_cleaned = df_cleaned.replace([np.nan, np.inf, -np.inf], None)

    return {
        "original": {
            "columns": df_original.columns.tolist(),
            "data": df_original.head(10).to_dict(orient="records")
        },
        "cleaned": {
            "columns": df_cleaned.columns.tolist(),
            "data": df_cleaned.head(10).to_dict(orient="records")
        }
    }


# ================================
# DOWNLOAD API
# ================================
@app.get("/download/{dataset_id}")
def download_file(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()

    if not dataset or not dataset.cleaned_filepath:
        return {"error": "Cleaned file not available"}

    return FileResponse(
        path=dataset.cleaned_filepath,
        filename=f"cleaned_{dataset.filename}",
        media_type="application/octet-stream"
    )


# ================================
# ANALYZE API
# ================================
@app.get("/analyze/{dataset_id}")
def analyze_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()

    if not dataset:
        return {"error": "Dataset not found"}

    file_path = dataset.cleaned_filepath if dataset.cleaned_filepath else dataset.filepath

    df = read_file(file_path)

    dept_result = detect_department(df)

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "department_analysis": dept_result,
        "column_names": df.columns.tolist(),
        "data_types": df.dtypes.astype(str).to_dict(),
        "missing_values": df.isnull().sum().to_dict(),
        "statistics": df.describe().fillna(0).to_dict()
    }