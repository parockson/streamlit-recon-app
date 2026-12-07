import streamlit as st
import pandas as pd
import io
import zipfile
from src.processor import process_recon_data, coerce_id_phone_columns
from src.report_generator import build_excel_workbook, build_raw_workbook

st.set_page_config(page_title="Reconciliation Dashboard", layout="wide")
st.title("📊 Financial Reconciliation App")

MATCH_SHEET = "Match Results"

uploaded_files = st.file_uploader(
    "Upload Recon Excel Workbooks (.xlsx) — each must contain a 'Match Results' sheet",
    type=["xlsx"],
    accept_multiple_files=True,
)


def _unique_filename(name: str, seen: set[str]) -> str:
    """Ensure each output filename is unique within a batch upload."""
    if name not in seen:
        seen.add(name)
        return name
    stem, dot, ext = name.rpartition(".")
    counter = 2
    while True:
        candidate = f"{stem}_{counter}{dot}{ext}" if dot else f"{name}_{counter}"
        if candidate not in seen:
            seen.add(candidate)
            return candidate
        counter += 1


def _render_file_result(res: dict, idx: int) -> None:
    """Render summaries, transaction reports, and download buttons for one workbook."""
    summaries = res["summaries"]
    reports = res["reports"]
    recon_filename = res["recon_filename"]
    raw_filename = res["raw_filename"]

    # ── 1. Summaries Display ──────────────────────────────────────────────
    st.header("📈 Summaries")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("1. Total Summary")
        st.dataframe(summaries["s1_total"])

        st.subheader("3. Xchange Match Summary (Exchange=Y, External=N)")
        st.dataframe(summaries["s3_xchange_only"])

    with col2:
        st.subheader("2. Match Summary (Exchange=Y, External=Y)")
        st.dataframe(summaries["s2_match"])

        st.subheader("4. External Summary (Exchange=N, External=Y)")
        st.dataframe(summaries["s4_ext_only"])

    # ── 2. Detailed Transaction Reports ───────────────────────────────────
    st.divider()
    st.header("📋 Transaction Reports")

    t1, t2, t3 = st.tabs([
        "5. Match Transactions",
        "6. Xchange Match Transactions",
        "7. External Match Transactions",
    ])

    with t1:
        st.dataframe(reports["match_txns"])
    with t2:
        st.dataframe(reports["xchange_txns"])
    with t3:
        st.dataframe(reports["external_txns"])

    # ── 3. Downloads ───────────────────────────────────────────────────────
    st.divider()
    st.subheader("📥 Downloads")

    dl_col1, dl_col2 = st.columns(2)

    with dl_col1:
        st.download_button(
            label="📊 Download Recon Report",
            help=f"Processed reconciliation report → {recon_filename}",
            data=res["recon_data"],
            file_name=recon_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"dl_recon_{idx}",
            width="stretch",
        )
        st.caption(f"`{recon_filename}`")

    with dl_col2:
        st.download_button(
            label="🗂️ Download Raw Workbook",
            help=f"Full original workbook (all sheets) → {raw_filename}",
            data=res["raw_data"],
            file_name=raw_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"dl_raw_{idx}",
            width="stretch",
        )
        st.caption(f"`{raw_filename}`")


if uploaded_files:
    results = []
    seen_recon_names: set[str] = set()
    seen_raw_names: set[str] = set()

    for uploaded_file in uploaded_files:
        file_bytes = uploaded_file.read()
        all_sheets: dict[str, pd.DataFrame] = pd.read_excel(
            io.BytesIO(file_bytes), sheet_name=None
        )

        # Preserve ID / phone columns as clean strings across every sheet
        all_sheets = {name: coerce_id_phone_columns(df) for name, df in all_sheets.items()}

        # Validate that Match Results sheet exists
        if MATCH_SHEET not in all_sheets:
            st.error(
                f"❌ **{uploaded_file.name}** does not contain a sheet named **'{MATCH_SHEET}'**. "
                f"Found sheets: {', '.join(all_sheets.keys())}"
            )
            continue

        match_df = all_sheets[MATCH_SHEET]
        summaries, reports, base_name = process_recon_data(match_df)

        recon_filename = _unique_filename(base_name, seen_recon_names)
        raw_filename = _unique_filename(
            base_name.replace("_recon.xlsx", "_recon-raw.xlsx"), seen_raw_names
        )

        results.append({
            "source_name": uploaded_file.name,
            "summaries": summaries,
            "reports": reports,
            "recon_filename": recon_filename,
            "raw_filename": raw_filename,
            "recon_data": build_excel_workbook(summaries, reports),
            "raw_data": build_raw_workbook(all_sheets),
        })

    if results:
        st.success(
            f"✅ Processed {len(results)} of {len(uploaded_files)} workbook(s)."
        )

        # Offer batch ZIP downloads when multiple workbooks are processed
        if len(results) > 1:
            recon_zip_buf = io.BytesIO()
            raw_zip_buf = io.BytesIO()
            with zipfile.ZipFile(recon_zip_buf, "w", zipfile.ZIP_DEFLATED) as zf_recon, \
                 zipfile.ZipFile(raw_zip_buf, "w", zipfile.ZIP_DEFLATED) as zf_raw:
                for res in results:
                    zf_recon.writestr(res["recon_filename"], res["recon_data"])
                    zf_raw.writestr(res["raw_filename"], res["raw_data"])

            zip_col1, zip_col2 = st.columns(2)
            with zip_col1:
                st.download_button(
                    label=f"📦 Download All Recon Reports ({len(results)} files as ZIP)",
                    data=recon_zip_buf.getvalue(),
                    file_name="all_recon_reports.zip",
                    mime="application/zip",
                    key="dl_all_recon_zip",
                    width="stretch",
                )
            with zip_col2:
                st.download_button(
                    label=f"🗂️ Download All Raw Workbooks ({len(results)} files as ZIP)",
                    data=raw_zip_buf.getvalue(),
                    file_name="all_raw_workbooks.zip",
                    mime="application/zip",
                    key="dl_all_raw_zip",
                    width="stretch",
                )

            tabs = st.tabs([res["source_name"] for res in results])
            for idx, (tab, res) in enumerate(zip(tabs, results)):
                with tab:
                    _render_file_result(res, idx)
        else:
            _render_file_result(results[0], 0)