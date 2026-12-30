from sequence import analyze_sequence

dna = "ATGGCCATTGTA"

result = analyze_sequence(dna)

for key, value in result.items():
    print(key, ":", value)