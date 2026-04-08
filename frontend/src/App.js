import React, { useEffect, useState } from "react";

function App() {
  const [datasets, setDatasets] = useState([]);
  const [preview, setPreview] = useState({ columns: [], data: [] });
  const [compare, setCompare] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [cleanReport, setCleanReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [file, setFile] = useState(null);

  const API = "http://127.0.0.1:8000";

  // =====================
  // LOAD DATASETS
  // =====================
  const loadDatasets = async () => {
    try {
      const res = await fetch(`${API}/datasets`);
      const data = await res.json();
      setDatasets(data);
    } catch (err) {
      console.error("Datasets fetch error:", err);
    }
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  // =====================
  // UPLOAD FILE
  // =====================
  const uploadFile = async () => {
    if (!file) {
      alert("Please select a file first");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    try {
      const res = await fetch(`${API}/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();

      if (data.error) {
        alert(data.error);
      } else {
        alert("✅ File uploaded successfully!");
        setFile(null);
        loadDatasets();
      }
    } catch (err) {
      console.error(err);
      alert("Upload failed");
    }
    setLoading(false);
  };

  // =====================
  // PREVIEW (NO RESET HERE)
  // =====================
  const loadPreview = async (id) => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/preview/${id}`);
      const data = await res.json();
      setPreview(data);
      setCompare(null);
      setAnalysis(null);
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  };

  // =====================
  // CLEAN
  // =====================
  const cleanData = async (id) => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/clean/${id}`, { method: "POST" });
      const data = await res.json();

      if (data.report) {
        setCleanReport(data.report);
      }

      await loadPreview(id);
      alert("✅ Cleaned!");
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  };

  // =====================
  // PREVIEW BUTTON HANDLER (RESET HERE)
  // =====================
  const handlePreviewClick = (id) => {
    setCleanReport(null);
    loadPreview(id);
  };

  // =====================
  // COMPARE
  // =====================
  const compareData = async (id) => {
    setLoading(true);
    setCleanReport(null);

    try {
      const res = await fetch(`${API}/compare/${id}`);
      const data = await res.json();

      if (data.error) {
        alert(data.error);
        setLoading(false);
        return;
      }

      setCompare(data);
      setAnalysis(null);
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  };

  // =====================
  // ANALYZE
  // =====================
  const analyzeData = async (id) => {
    setLoading(true);
    setCleanReport(null);

    try {
      const res = await fetch(`${API}/analyze/${id}`);
      const data = await res.json();
      setAnalysis(data);
      setCompare(null);
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  };

  // =====================
  // DOWNLOAD
  // =====================
  const downloadFile = (id) => {
    window.open(`${API}/download/${id}`, "_blank");
  };

  return (
    <div style={{ padding: "20px" }}>
      <h1>AI Data Analyzer 🚀</h1>

      {loading && <p>⏳ Processing...</p>}

      {/* ===================== UPLOAD ===================== */}
      <h2>Upload Dataset</h2>
      <input type="file" onChange={(e) => setFile(e.target.files[0])} />
      <button onClick={uploadFile}>Upload</button>

      {/* ===================== DATASETS ===================== */}
      <h2>Datasets</h2>
      <table border="1">
        <thead>
          <tr>
            <th>ID</th>
            <th>Filename</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {datasets?.map((file) => (
            <tr key={file.id}>
              <td>{file.id}</td>
              <td>{file.filename}</td>
              <td>
                <button onClick={() => handlePreviewClick(file.id)}>Preview</button>
                <button onClick={() => cleanData(file.id)}>Clean</button>
                <button onClick={() => compareData(file.id)}>Compare</button>
                <button onClick={() => analyzeData(file.id)}>Analyze 🔥</button>
                <button onClick={() => downloadFile(file.id)}>Download</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* ===================== PREVIEW ===================== */}
      {preview?.data?.length > 0 && (
        <>
          <h2>Preview</h2>
          <table border="1">
            <thead>
              <tr>
                {preview?.columns?.map((col, i) => (
                  <th key={i}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview?.data?.map((row, i) => (
                <tr key={i}>
                  {preview?.columns?.map((col, j) => (
                    <td key={j}>{row[col]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      {/* ===================== CLEAN REPORT ===================== */}
      {cleanReport && (
        <>
          <h2>🧹 Cleaning Report</h2>

          <p><b>Original Rows:</b> {cleanReport.original_rows}</p>
          <p><b>Final Rows:</b> {cleanReport.final_rows}</p>

          <p><b>Rows Removed:</b> {cleanReport.rows_removed}</p>
          <p><b>Columns Removed:</b> {cleanReport.columns_removed}</p>
          <p><b>Duplicates Removed:</b> {cleanReport.duplicates_removed}</p>
          <p><b>Missing Values Fixed:</b> {cleanReport.missing_values_fixed}</p>
          <p><b>Outliers Capped:</b> {cleanReport.outliers_capped}</p>

          <h3 style={{ color: "red" }}>
            Dirty Data: {cleanReport.dirty_data_percentage}%
          </h3>

          <h3 style={{ color: "green" }}>
            Clean Data: {cleanReport.clean_data_percentage}%
          </h3>
          {cleanReport.analysis_ready_percentage && (
  <h2 style={{ color: "blue" }}>
    🧠 Analysis Ready: {cleanReport.analysis_ready_percentage}%
  </h2>
)}

{cleanReport.advanced_fixes && (
  <>
    <h3>🚀 Advanced Fixes</h3>
    <p>Email Fixed: {cleanReport.advanced_fixes.invalid_emails_fixed}</p>
    <p>Salary Converted: {cleanReport.advanced_fixes.salary_converted}</p>
    <p>Department Normalized: {cleanReport.advanced_fixes.department_normalized}</p>
    <p>Score Fixed: {cleanReport.advanced_fixes.score_fixed}</p>
  </>
)}
        </>
      )}

      {/* ===================== ANALYSIS ===================== */}
      {analysis && (
        <>
          <h2>Analysis</h2>

          <h3>🧠 Department Analysis</h3>

          <p style={{ fontSize: "18px", color: "green" }}>
            <b>Dominant Department:</b>{" "}
            {analysis?.department_analysis?.dominant_department}
          </p>

          <h4>Detected Departments:</h4>
          {analysis?.department_analysis?.detected_departments?.map((dept) => (
            <p key={dept}>• {dept}</p>
          ))}

          <h4>Confidence Scores:</h4>
          {Object.entries(
            analysis?.department_analysis?.confidence || {}
          ).map(([dept, val]) => (
            <p key={dept}>
              {dept}: {val}%
            </p>
          ))}

          <p><b>Rows:</b> {analysis.rows}</p>
          <p><b>Columns:</b> {analysis.columns}</p>
        </>
      )}

      {/* ===================== COMPARE ===================== */}
      {compare && (
        <>
          <h2>Compare</h2>
          <div style={{ display: "flex", gap: "40px" }}>
            <div>
              <h3>Original</h3>
              <table border="1">
                <thead>
                  <tr>
                    {compare?.original?.columns?.map((col, i) => (
                      <th key={i}>{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {compare?.original?.data?.map((row, i) => (
                    <tr key={i}>
                      {compare?.original?.columns?.map((col, j) => (
                        <td key={j}>{row[col]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div>
              <h3>Cleaned</h3>
              <table border="1">
                <thead>
                  <tr>
                    {compare?.cleaned?.columns?.map((col, i) => (
                      <th key={i}>{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {compare?.cleaned?.data?.map((row, i) => (
                    <tr key={i}>
                      {compare?.cleaned?.columns?.map((col, j) => (
                        <td key={j}>{row[col]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default App;