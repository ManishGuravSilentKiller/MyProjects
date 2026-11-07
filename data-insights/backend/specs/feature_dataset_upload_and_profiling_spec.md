# Feature Specification: Dataset Upload, Parquet Conversion & Profiling

> **Feature Identifier**: `feature_dataset_upload_and_profiling`  
> **Status**: Approved & Baseline  
> **Target Release**: v0.1.0  
> **Scope**: Backend API & Analytical Engine

---

## 1. Overview & Business Value
Users need to upload tabular datasets in standard formats (`.csv`, `.xlsx`, `.parquet`) and immediately have them converted to high-performance `.parquet` format. The system must automatically extract column schemas, data types, null percentages, distinct value distributions, and summary statistics via DuckDB.

---

## 2. API Endpoints

### `POST /api/datasets/upload`
- **Consumes**: `multipart/form-data` (`file: UploadFile`, `name?: str`)
- **Supported File Types**: `.csv`, `.xlsx`, `.parquet`
- **Response**: `DatasetDetailResponse` (HTTP 201)

### `GET /api/datasets`
- **Summary**: List all uploaded datasets
- **Response**: `List[DatasetSummaryResponse]` (HTTP 200)

### `GET /api/datasets/{dataset_id}`
- **Summary**: Retrieve detailed metadata and summary stats for a dataset
- **Response**: `DatasetDetailResponse` (HTTP 200)

### `GET /api/datasets/{dataset_id}/preview`
- **Summary**: Return first N rows (default 50) of the dataset directly via DuckDB
- **Query Params**: `limit: int = 50`, `offset: int = 0`
- **Response**: `DatasetPreviewResponse` (columns, rows, total_rows)

---

## 3. DuckDB Analytical Logic
1. **Conversion**: Ingest uploaded stream using `PyArrow` / `Polars` and write to `storage/datasets/{dataset_id}.parquet`.
2. **Profiling Query**:
   ```sql
   DESCRIBE SELECT * FROM read_parquet('storage/datasets/{dataset_id}.parquet');
   SUMMARIZE SELECT * FROM read_parquet('storage/datasets/{dataset_id}.parquet');
   ```
3. Extracts row count, column names, column data types, min, max, avg, null counts, and distinct value counts.

---

## 4. PostgreSQL Schema
Uses the `datasets` table defined in `backend/scripts/schema.sql`.

---

## 5. TDD Test Cases (`tests/test_datasets.py`)
- `test_upload_csv_successful_conversion_and_profiling`
- `test_upload_excel_successful_conversion`
- `test_upload_invalid_file_type_rejected`
- `test_get_dataset_preview_returns_correct_rows`
