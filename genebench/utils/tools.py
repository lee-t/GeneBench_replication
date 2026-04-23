"""Bioinformatics helper functions used by GeneBench problems and agents."""

from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Codon table (DNA codons → single-letter amino acid codes)
# ---------------------------------------------------------------------------

_CODON_TABLE: Dict[str, str] = {
    "TTT": "F", "TTC": "F", "TTA": "L", "TTG": "L",
    "CTT": "L", "CTC": "L", "CTA": "L", "CTG": "L",
    "ATT": "I", "ATC": "I", "ATA": "I", "ATG": "M",
    "GTT": "V", "GTC": "V", "GTA": "V", "GTG": "V",
    "TCT": "S", "TCC": "S", "TCA": "S", "TCG": "S",
    "CCT": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "ACT": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "GCT": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "TAT": "Y", "TAC": "Y", "TAA": "*", "TAG": "*",
    "CAT": "H", "CAC": "H", "CAA": "Q", "CAG": "Q",
    "CAT": "H", "CAC": "H", "CAA": "Q", "CAG": "Q",
    "AAT": "N", "AAC": "N", "AAA": "K", "AAG": "K",
    "GAT": "D", "GAC": "D", "GAA": "E", "GAG": "E",
    "TGT": "C", "TGC": "C", "TGA": "*", "TGG": "W",
    "CGT": "R", "CGC": "R", "CGA": "R", "CGG": "R",
    "AGT": "S", "AGC": "S", "AGA": "R", "AGG": "R",
    "GGT": "G", "GGC": "G", "GGA": "G", "GGG": "G",
}

_COMPLEMENT: Dict[str, str] = {
    "A": "T", "T": "A", "G": "C", "C": "G",
    "a": "t", "t": "a", "g": "c", "c": "g",
    "N": "N", "n": "n",
}

_STOP_CODONS = {"TAA", "TAG", "TGA"}


# ---------------------------------------------------------------------------
# Sequence utilities
# ---------------------------------------------------------------------------


def reverse_complement(seq: str) -> str:
    """Return the reverse complement of a DNA sequence (uppercase output)."""
    seq = seq.upper()
    comp = "".join(_COMPLEMENT.get(base, "N") for base in seq)
    return comp[::-1]


def gc_content(seq: str) -> float:
    """Return GC content as a percentage (0–100).

    Ignores ambiguous bases (non-ATGC characters).
    """
    seq = seq.upper()
    total = sum(1 for b in seq if b in "ATGC")
    if total == 0:
        return 0.0
    gc = sum(1 for b in seq if b in "GC")
    return round(gc / total * 100, 2)


def translate(seq: str, stop_symbol: str = "*") -> str:
    """Translate a DNA sequence into a protein sequence.

    Translation starts from the first codon and stops at the first stop codon
    (inclusive if *stop_symbol* is non-empty) or when the sequence runs out.
    """
    seq = seq.upper()
    protein = []
    for i in range(0, len(seq) - 2, 3):
        codon = seq[i : i + 3]
        aa = _CODON_TABLE.get(codon, "X")
        if aa == "*":
            if stop_symbol:
                protein.append(stop_symbol)
            break
        protein.append(aa)
    return "".join(protein)


def find_orfs(seq: str, min_length: int = 3) -> List[Tuple[int, int, str]]:
    """Find all ORFs in all 6 reading frames of *seq*.

    Returns a list of tuples: (start, end, orf_sequence).
    Only complete ORFs (ATG … stop codon) are returned.
    *min_length* is the minimum number of codons (including start and stop).
    """
    seq = seq.upper()
    orfs: List[Tuple[int, int, str]] = []

    def _scan(s: str, offset: int, reverse: bool) -> None:
        for frame in range(3):
            i = frame
            while i < len(s) - 2:
                codon = s[i : i + 3]
                if codon == "ATG":
                    # Look for the next in-frame stop codon
                    for j in range(i + 3, len(s) - 2, 3):
                        stop = s[j : j + 3]
                        if stop in _STOP_CODONS:
                            orf_len = (j + 3 - i) // 3
                            if orf_len >= min_length:
                                orf_seq = s[i : j + 3]
                                if reverse:
                                    start = len(seq) - offset - (j + 3)
                                    end = len(seq) - offset - i
                                else:
                                    start = i + offset
                                    end = j + 3 + offset
                                orfs.append((start, end, orf_seq))
                            break
                i += 3

    _scan(seq, 0, False)
    rc = reverse_complement(seq)
    _scan(rc, 0, True)
    return orfs


def tm_wallace(seq: str) -> float:
    """Estimate primer Tm using the Wallace rule.

    Tm = 4*(G+C) + 2*(A+T)  (degrees Celsius, valid for primers ≤ 20 bp)
    """
    seq = seq.upper()
    gc = sum(1 for b in seq if b in "GC")
    at = sum(1 for b in seq if b in "AT")
    return float(4 * gc + 2 * at)


def restriction_sites(seq: str, enzyme_dict: Dict[str, str]) -> Dict[str, List[int]]:
    """Find restriction enzyme cut sites in *seq*.

    *enzyme_dict* maps enzyme names to their recognition sequences
    (e.g., ``{"EcoRI": "GAATTC"}``).

    Returns a dict mapping enzyme names to lists of 0-based start positions
    of each recognition site in *seq*.
    """
    seq = seq.upper()
    results: Dict[str, List[int]] = {}
    for enzyme, site in enzyme_dict.items():
        site = site.upper()
        positions = []
        start = 0
        while True:
            pos = seq.find(site, start)
            if pos == -1:
                break
            positions.append(pos)
            start = pos + 1
        results[enzyme] = positions
    return results
