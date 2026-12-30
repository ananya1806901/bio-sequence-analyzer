
from flask import Flask, render_template, request, send_file, session, redirect, url_for
from sequence import analyze_sequence
from auth import auth_bp
from database import create_tables, get_db_connection
from Bio import SeqIO
from io import StringIO, BytesIO

app = Flask(__name__)

# Session security
app.secret_key = "biosequence-development-key-change-later"

# Register authentication routes
app.register_blueprint(auth_bp)

# Create database tables
create_tables()


# HOME / DNA ANALYZER
@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        dna = request.form.get("dna", "").strip()
        fasta_file = request.files.get("fasta_file")

        try:

            # FASTA file upload
            if fasta_file and fasta_file.filename:

                if not fasta_file.filename.lower().endswith((".fasta", ".fa")):
                    raise ValueError("Please upload a .fasta or .fa file.")

                content = fasta_file.read().decode("utf-8")

                records = list(
                    SeqIO.parse(StringIO(content), "fasta")
                )

                if len(records) == 0:
                    raise ValueError("No valid FASTA sequence found.")

                if len(records) > 1:
                    raise ValueError(
                        "Please upload a FASTA file containing only one sequence."
                    )

                dna = str(records[0].seq)

            # Analyze DNA sequence
            result = analyze_sequence(dna)

            # Save analysis for logged-in users
            if session.get("user_id"):

                conn = get_db_connection()

                try:
                    conn.execute(
                        """
                        INSERT INTO analyses
                        (user_id, dna, complementary, mrna, protein)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            session["user_id"],
                            result["dna"],
                            result["complementary"],
                            result["mrna"],
                            result["protein"]
                        )
                    )

                    conn.commit()

                finally:
                    conn.close()

            return render_template(
                "result.html",
                result=result
            )

        except (ValueError, UnicodeDecodeError) as error:

            return render_template(
                "dashboard.html",
                error=str(error),
                dna=dna
            )

    return render_template("dashboard.html")



@app.route("/download", methods=["POST"])
def download():

    dna = request.form.get("dna", "")

    try:

        result = analyze_sequence(dna)

        report = f"""
========================================
       BIOSEQUENCE ANALYZER
          ANALYSIS REPORT
========================================

1. ORIGINAL DNA SEQUENCE
----------------------------------------
{result['dna']}

2. COMPLEMENTARY DNA
----------------------------------------
{result['complementary']}

3. mRNA SEQUENCE
----------------------------------------
{result['mrna']}

4. PROTEIN SEQUENCE
----------------------------------------
{result['protein'] if result['protein'] else 'No amino acids translated'}

5. SEQUENCE STATISTICS
----------------------------------------
Sequence Length: {result['length']} bp

Adenine (A): {result['a_count']}
Thymine (T): {result['t_count']}
Guanine (G): {result['g_count']}
Cytosine (C): {result['c_count']}

GC Content: {result['gc_percentage']}%
AT Content: {result['at_percentage']}%

6. CODON ANALYSIS
----------------------------------------
Start Codon Positions: {result['start_codons']}
Stop Codon Positions: {result['stop_codons']}

7. OPEN READING FRAME (ORF) ANALYSIS
----------------------------------------
Total ORFs Detected: {len(result['orfs'])}
"""

        for index, orf in enumerate(result['orfs'], start=1):

            report += f"""

ORF {index}
----------------------------------------
Reading Frame: {orf['frame']}
Start Position: {orf['start_position']}
End Position: {orf['end_position']}
Start Codon: {orf['start_codon']}
Stop Codon: {orf['stop_codon']}
ORF Length: {orf['orf_length']} bp

ORF DNA:
{orf['orf_sequence']}

Translated Protein:
{orf['protein']}
"""

        if not result['orfs']:
            report += "\nNo complete ORFs detected in the three forward reading frames.\n"

        report += """

========================================
           END OF REPORT
========================================
"""

        file = BytesIO(report.encode("utf-8"))
        file.seek(0)

        return send_file(
            file,
            as_attachment=True,
            download_name="BioSequence_Analysis_Report.txt",
            mimetype="text/plain"
        )

    except ValueError as error:
        return str(error), 400

# ANALYSIS HISTORY AND SEARCH
@app.route("/history")
def history():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    search_query = request.args.get("search", "").strip()

    conn = get_db_connection()

    if search_query:

        analyses = conn.execute(
            """
            SELECT *
            FROM analyses
            WHERE user_id = ?
            AND (
                dna LIKE ?
                OR protein LIKE ?
                OR CAST(id AS TEXT) LIKE ?
            )
            ORDER BY created_at DESC
            """,
            (
                session["user_id"],
                f"%{search_query}%",
                f"%{search_query}%",
                f"%{search_query}%"
            )
        ).fetchall()

    else:

        analyses = conn.execute(
            """
            SELECT *
            FROM analyses
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (session["user_id"],)
        ).fetchall()

    conn.close()

    return render_template(
        "history.html",
        analyses=analyses,
        search_query=search_query
    )


# USER PROFILE
@app.route("/profile")
def profile():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    conn = get_db_connection()

    # Get logged-in user's details
    user = conn.execute(
        """
        SELECT *
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    # Count total analyses performed by the user
    total_analyses = conn.execute(
        """
        SELECT COUNT(*)
        FROM analyses
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()[0]

    conn.close()

    return render_template(
        "profile.html",
        user=user,
        total_analyses=total_analyses
    )


# DOWNLOAD REPORT FROM HISTORY
@app.route("/download_history/<int:analysis_id>")
def download_history(analysis_id):

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    conn = get_db_connection()

    analysis = conn.execute(
        """
        SELECT *
        FROM analyses
        WHERE id = ? AND user_id = ?
        """,
        (analysis_id, session["user_id"])
    ).fetchone()

    conn.close()

    if analysis is None:
        return "Analysis not found.", 404

    report = f"""
DNA TO PROTEIN ANALYSIS REPORT
================================

DNA Sequence:
{analysis['dna']}

Complementary DNA:
{analysis['complementary']}

mRNA Sequence:
{analysis['mrna']}

Protein Sequence:
{analysis['protein']}

Analysis Date:
{analysis['created_at']}
"""

    file = BytesIO(report.encode("utf-8"))
    file.seek(0)

    return send_file(
        file,
        as_attachment=True,
        download_name=f"DNA_Analysis_{analysis_id}.txt",
        mimetype="text/plain"
    )


if __name__ == "__main__":
    app.run(debug=True)
