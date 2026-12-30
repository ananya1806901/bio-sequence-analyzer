
from Bio.Seq import Seq


def validate_dna(dna):
    """Validate and clean the DNA sequence."""

    dna = "".join(dna.split()).upper()

    if not dna:
        raise ValueError("Please enter a DNA sequence.")

    valid_bases = set("ATGC")

    for base in dna:
        if base not in valid_bases:
            raise ValueError(
                f"Invalid nucleotide '{base}'. Only A, T, G and C are allowed."
            )

    if len(dna) < 3:
        raise ValueError("DNA sequence must contain at least 3 bases.")

    return dna


def get_complementary_dna(dna):
    return str(Seq(dna).complement())


def transcribe_dna(dna):
    return str(Seq(dna).transcribe())


def translate_mrna(mrna):
    sequence = Seq(mrna)

    # Translate complete codons from the first reading frame.
    complete_length = (len(sequence) // 3) * 3
    sequence = sequence[:complete_length]

    protein = sequence.translate(to_stop=True)

    return str(protein)


def find_codons(dna):
    start_codons = []
    stop_codons = []

    stop_list = ["TAA", "TAG", "TGA"]

    for i in range(0, len(dna) - 2, 3):
        codon = dna[i:i + 3]

        if codon == "ATG":
            start_codons.append(i + 1)

        if codon in stop_list:
            stop_codons.append(i + 1)

    return start_codons, stop_codons



def detect_orfs(dna):

    start_codon = "ATG"
    stop_codons = ["TAA", "TAG", "TGA"]

    orfs = []

    # Check all three forward reading frames
    for frame in range(3):

        for start in range(frame, len(dna) - 2, 3):

            codon = dna[start:start + 3]

            if codon == start_codon:

                # Search for an in-frame stop codon
                for stop in range(start + 3, len(dna) - 2, 3):

                    stop_codon = dna[stop:stop + 3]

                    if stop_codon in stop_codons:

                        orf_dna = dna[start:stop + 3]

                        protein = str(
                            Seq(orf_dna).translate(to_stop=True)
                        )

                        orfs.append({
                            "frame": frame + 1,
                            "start_position": start + 1,
                            "end_position": stop + 3,
                            "start_codon": start_codon,
                            "stop_codon": stop_codon,
                            "orf_length": len(orf_dna),
                            "orf_sequence": orf_dna,
                            "protein": protein
                        })

                        break

    return orfs


def calculate_statistics(dna):

    length = len(dna)

    a_count = dna.count("A")
    t_count = dna.count("T")
    g_count = dna.count("G")
    c_count = dna.count("C")

    gc_content = ((g_count + c_count) / length) * 100
    at_content = ((a_count + t_count) / length) * 100

    return {
        "length": length,
        "a_count": a_count,
        "t_count": t_count,
        "g_count": g_count,
        "c_count": c_count,
        "gc_percentage": round(gc_content, 2),
        "at_percentage": round(at_content, 2)
    }


def analyze_sequence(dna):

    dna = validate_dna(dna)

    complementary = get_complementary_dna(dna)
    mrna = transcribe_dna(dna)
    protein = translate_mrna(mrna)

    starts, stops = find_codons(dna)
    orfs = detect_orfs(dna)

    statistics = calculate_statistics(dna)

    return {
    "dna": dna,
    "complementary": complementary,
    "mrna": mrna,
    "protein": protein,
    "start_codons": starts,
    "stop_codons": stops,
    "orfs": orfs,
    **statistics
}