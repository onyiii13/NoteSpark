import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from video_library import load_library


MIN_MATCH_SCORE = 0.7
_TOKEN_PATTERN = re.compile(r"(?u)\b\w\w+\b")
_IRREGULAR_LEMMAS = {
    "am": "be", "are": "be", "is": "be", "was": "be", "were": "be",
    "been": "be", "being": "be",
    "has": "have", "had": "have", "having": "have",
    "does": "do", "did": "do", "done": "do", "doing": "do",
    "went": "go", "gone": "go", "going": "go",
    "ran": "run", "running": "run",
    "studied": "study", "studies": "study",
    "carried": "carry", "carries": "carry",
    "built": "build", "found": "find", "made": "make",
    "took": "take", "taken": "take", "wrote": "write",
    "written": "write", "gave": "give", "given": "give",
    "saw": "see", "seen": "see", "fed": "feed",
}

_E_DROP_LEMMAS = {
    "charge", "change", "close", "create", "derive", "discharge",
    "drive", "excite", "generate", "increase", "measure", "move",
    "reduce", "store", "use",
}


def _lemmatize_token(token):
    """Reduce common English inflections without external models or corpora."""
    irregular = _IRREGULAR_LEMMAS.get(token)
    if irregular:
        return irregular

    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 5 and token.endswith("ing"):
        root = token[:-3]
        if len(root) > 2 and root[-1] == root[-2]:
            root = root[:-1]
        if root + "e" in _E_DROP_LEMMAS:
            return root + "e"
        return root
    if len(token) > 4 and token.endswith("ied"):
        return token[:-3] + "y"
    if len(token) > 4 and token.endswith("ed"):
        root = token[:-2]
        if len(root) > 2 and root[-1] == root[-2]:
            root = root[:-1]
        if root + "e" in _E_DROP_LEMMAS:
            return root + "e"
        return root
    if len(token) > 4 and token.endswith(("ches", "shes", "sses", "xes", "zes")):
        return token[:-2]
    if (
        len(token) > 3
        and token.endswith("s")
        and not token.endswith(("ics", "is", "ss", "us"))
    ):
        return token[:-1]
    return token


def _lemmatizing_tokenizer(text):
    return [
        _lemmatize_token(token.lower())
        for token in _TOKEN_PATTERN.findall(text)
    ]


_LEMMATIZED_ENGLISH_STOP_WORDS = sorted({
    _lemmatize_token(word) for word in ENGLISH_STOP_WORDS
})


VIDEO_SEARCH_DETAILS = {
    "circuit-theory-1": (
        "Circuit analysis, voltage, current, resistance, Ohm's law, series and "
        "parallel circuits, equivalent resistance, and step-by-step network solving."
    ),
    "digital-electronics-analog-to-digital-math": (
        "Analog-to-digital conversion, continuous signals, sampling, quantization, "
        "binary representation, sample values, and digital signal conversion."
    ),
    "digital-electronics-beyond-the-binary": (
        "Binary data, multi-bit representations, number bases, digital information, "
        "binary-coded decimal BCD, 8421 and 8-4-2-1 weighted code, decimal digits, "
        "four-bit groups, and ways computers represent values beyond a single binary digit."
    ),
    "digital-electronics-complements-binary-math": (
        "Binary complements, one complement, two's complement, signed numbers, "
        "binary arithmetic, negative values, addition, and subtraction."
    ),
    "digital-electronics-data-and-number-systems": (
        "Binary, decimal, octal, and hexadecimal number systems, base conversion, "
        "digital data, positional notation, and numeric representation."
    ),
    "digital-electronics-decoding-alphanumeric-codes": (
        "Digital character codes, alphanumeric encoding, letters, digits, symbols, "
        "binary code groups, and interpreting encoded text."
    ),
    "digital-electronics-decoding-digital-numbers": (
        "Decoding binary numbers, bit patterns, numeric codes, place values, "
        "digital representations, and interpreting encoded values."
    ),
    "digital-electronics-digital-logic-basics": (
        "Logic gates, AND, OR, NOT, XOR, NAND, NOR, truth tables, Boolean logic, "
        "digital circuits, binary inputs, and combinational outputs."
    ),
    "digital-electronics-error-detection-codes": (
        "Error detection in digital data, parity bits, redundant bits, code words, "
        "transmission errors, stored data, and checking binary messages."
    ),
    "digital-electronics-how-computers-subtract-by-adding": (
        "Binary subtraction using addition, two's complement, complements, carry, "
        "borrow, signed binary arithmetic, and how processors subtract numbers."
    ),
    "digital-electronics-programmable-logic-arrays": (
        "Programmable logic arrays, PLA, programmable AND and OR planes, product "
        "terms, Boolean functions, and configurable combinational logic."
    ),
    "digital-electronics-counters-and-circuit-glitches": (
        "Digital counters, binary counting, clock pulses, state transitions, "
        "propagation delay, ripple counters, and glitches in logic circuits."
    ),
    "digital-electronics-number-systems-binary-math": (
        "Binary arithmetic and number systems, base conversion, decimal and "
        "hexadecimal values, place value, and calculations with binary numbers."
    ),
    "digital-electronics-hamming-code-mystery": (
        "Hamming codes, parity bits, error correction, locating flipped bits, "
        "single-bit errors, redundant data, and correcting binary messages."
    ),
    "digital-electronics-boolean-algebra": (
        "Boolean algebra, logic expressions, Boolean identities, De Morgan's laws, "
        "simplification, minterms, maxterms, and reducing digital logic circuits."
    ),
    "digital-electronics-combinational-logic": (
        "Combinational logic, logic gates, Boolean expressions, truth tables, "
        "current input values, circuit outputs, and digital logic design."
    ),
    "digital-electronics-digital-translator": (
        "Digital code translation, binary codes, converting between representations, "
        "encoded information, input and output codes, and digital systems."
    ),
    "digital-electronics-canonical-forms": (
        "Canonical Boolean forms, sum of products, product of sums, minterms, "
        "maxterms, truth tables, and standard logic-function representations."
    ),
    "digital-electronics-clocked-sr-flip-flops": (
        "Clocked SR flip-flops, set and reset inputs, clock signals, truth tables, "
        "latches, sequential logic, and storing one bit of digital information."
    ),
    "digital-electronics-building-digital-memory": (
        "Digital memory circuits, stored binary information, memory cells, "
        "flip-flops, latches, registers, and building blocks for computer memory."
    ),
    "digital-electronics-decoders-and-encoders": (
        "Digital decoders and encoders, binary input codes, output lines, code "
        "conversion, selecting signals, and translating digital patterns."
    ),
    "digital-electronics-logic-gates": (
        "Digital logic gates, AND, OR, NOT, XOR, NAND, NOR, XNOR, Boolean "
        "operations, truth tables, and basic digital circuit building blocks."
    ),
    "digital-electronics-logic-upgrades": (
        "Improving digital logic circuits, combining gates, circuit design, "
        "Boolean functions, more capable logic systems, and design upgrades."
    ),
    "digital-electronics-magnitude-comparators": (
        "Magnitude comparators, comparing binary numbers, greater-than, less-than, "
        "equal-to outputs, digital comparison circuits, and bit-by-bit comparison."
    ),
    "digital-electronics-mux-demux": (
        "Multiplexers and demultiplexers, MUX, DEMUX, selecting data inputs, "
        "routing digital signals, channel selection, and switching circuits."
    ),
    "digital-electronics-universal-gates": (
        "Universal logic gates, NAND and NOR, implementing Boolean functions, "
        "building AND OR NOT circuits, and realizing any digital logic function."
    ),
    "physical-electronics-architecture-of-solids": (
        "Solid-state structure, crystal lattices, atomic arrangement, bonding, "
        "energy bands, and how material structure affects electrical properties."
    ),
    "physical-electronics-bohr-atomic-model": (
        "Bohr atomic model, electrons, atomic energy levels, electron shells, "
        "energy transitions, and the structure of atoms."
    ),
    "physical-electronics-classification-of-solids": (
        "Conductors, semiconductors, insulators, electrical conductivity, energy "
        "bands, band gaps, valence band, conduction band, and solid materials."
    ),
    "digital-electronics-memory-building-blocks": (
        "Digital memory building blocks, storage circuits, flip-flops, latches, "
        "registers, binary data, and components that retain digital state."
    ),
    "physical-electronics-silicon-showdown": (
        "Silicon in electronics, semiconductor materials, silicon properties, "
        "integrated circuits, chips, and why silicon is used in modern devices."
    ),
    "circuit-theory-basic-laws-topology-kcl": (
        "Kirchhoff's current law KCL, Kirchhoff's voltage law KVL, circuit topology, "
        "nodes, branches, loops, meshes, conservation of charge, and energy."
    ),
    "circuit-theory-circuit-theorems": (
        "Circuit theorems, simplifying electrical networks, equivalent circuits, "
        "network analysis, solving voltage and current in complex circuits."
    ),
    "circuit-theory-fundamentals-of-circuits": (
        "Circuit fundamentals, voltage, current, resistance, circuit elements, "
        "Ohm's law, electrical networks, and basic circuit analysis."
    ),
    "circuit-theory-network-topology-energy-storage": (
        "Network topology, capacitors, inductors, energy storage, RC and RL "
        "circuits, transient response, first and second order circuits, op-amps."
    ),
    "circuit-theory-passive-active-elements-analysis": (
        "Passive and active circuit elements, resistors, capacitors, inductors, "
        "semiconductor devices, time-domain and frequency-domain analysis."
    ),
}

VIDEO_SEARCH_ALIASES = {
    "digital-electronics-beyond-the-binary": (
        "8241 binary code BCD 8421 weighted decimal code"
    ),
    "digital-electronics-digital-logic-basics": (
        "logic gates from scratch XOR logic gate truth table"
    ),
    "digital-electronics-logic-gates": (
        "logic gates from scratch XOR logic gate truth table"
    ),
    "circuit-theory-basic-laws-topology-kcl": (
        "Kirchhoff's Laws in Practice Kirchhoff voltage law Kirchhoff current law "
        "KVL KCL"
    ),
    "circuit-theory-network-topology-energy-storage": (
        "RC and RL Transient Response capacitor charging discharging"
    ),
}


def build_search_text(video):
    """Build a topic-rich document for matching video explanations."""
    title = str(video.get("title") or "")
    description = str(video.get("description") or "")
    course = str(video.get("course") or "").replace("-", " ").replace("_", " ")
    video_id = str(video.get("id") or "").replace("-", " ").replace("_", " ")
    video_key = str(video.get("id") or "")
    details = VIDEO_SEARCH_DETAILS.get(video_key, "")

    keywords = video.get("keywords") or []
    concepts = video.get("concepts") or []
    if isinstance(keywords, str):
        keywords = [keywords]
    if isinstance(concepts, str):
        concepts = [concepts]

    return " ".join([
        title,
        description,
        details,
        course,
        video_id,
        " ".join(map(str, keywords)),
        " ".join(map(str, concepts)),
    ]).strip()


def _query_chunks(query):
    chunks = [query.strip()]
    chunks.extend(
        part.strip()
        for part in re.split(r"[\n.!?;]+", query)
        if part.strip()
    )
    return list(dict.fromkeys(
        chunk for chunk in chunks
        if len(chunk.split()) >= 2
    ))


def search_videos(
    query,
    top_k=5,
    course=None,
    min_score=MIN_MATCH_SCORE,
    user_uid=None,
):
    """Return only catalog videos whose best TF-IDF chunk score meets the threshold."""
    if not isinstance(query, str) or not query.strip():
        return []
    if top_k <= 0:
        return []
    if not isinstance(min_score, (int, float)) or not 0 <= min_score <= 1:
        raise ValueError("min_score must be between 0 and 1.")

    videos = load_library()
    if user_uid is not None:
        videos = [
            video for video in videos
            if video.get("source") != "generated"
            or video.get("owner_uid") == user_uid
        ]
    if course:
        videos = [video for video in videos if video.get("course") == course]

    searchable = [
        (video, build_search_text(video))
        for video in videos
        if isinstance(video, dict)
    ]
    searchable = [(video, text) for video, text in searchable if text]
    if not searchable:
        return []

    videos = [video for video, _ in searchable]
    documents = [text for _, text in searchable]

    try:
        title_documents = [str(video.get("title") or "") for video in videos]
        alias_documents = [
            VIDEO_SEARCH_ALIASES.get(str(video.get("id") or ""), "")
            for video in videos
        ]
        title_vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            stop_words=_LEMMATIZED_ENGLISH_STOP_WORDS,
            tokenizer=_lemmatizing_tokenizer,
            token_pattern=None,
            ngram_range=(1, 1),
            sublinear_tf=True,
        )
        alias_vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            stop_words=_LEMMATIZED_ENGLISH_STOP_WORDS,
            tokenizer=_lemmatizing_tokenizer,
            token_pattern=None,
            ngram_range=(1, 1),
            sublinear_tf=True,
        )
        details_vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            stop_words=_LEMMATIZED_ENGLISH_STOP_WORDS,
            tokenizer=_lemmatizing_tokenizer,
            token_pattern=None,
            ngram_range=(1, 1),
            sublinear_tf=True,
        )
        title_matrix = title_vectorizer.fit_transform(title_documents)
        alias_matrix = alias_vectorizer.fit_transform(alias_documents)
        details_matrix = details_vectorizer.fit_transform(documents)
        best_scores = [0.0] * len(videos)
        for chunk in _query_chunks(query):
            title_query = title_vectorizer.transform([chunk])
            alias_query = alias_vectorizer.transform([chunk])
            details_query = details_vectorizer.transform([chunk])
            title_scores = cosine_similarity(title_query, title_matrix).flatten()
            alias_scores = cosine_similarity(alias_query, alias_matrix).flatten()
            details_scores = cosine_similarity(details_query, details_matrix).flatten()
            title_overlaps = title_matrix.multiply(title_query).getnnz(axis=1)
            alias_overlaps = alias_matrix.multiply(alias_query).getnnz(axis=1)
            details_overlaps = details_matrix.multiply(details_query).getnnz(axis=1)
            scores = []
            for index in range(len(videos)):
                eligible_scores = []
                if title_overlaps[index] >= 2:
                    eligible_scores.append(float(title_scores[index]))
                if alias_overlaps[index] >= 2:
                    eligible_scores.append(float(alias_scores[index]))
                if details_overlaps[index] >= 2:
                    eligible_scores.append(float(details_scores[index]))
                scores.append(max(eligible_scores, default=0.0))
            best_scores = [
                max(previous, float(score))
                for previous, score in zip(best_scores, scores)
            ]
    except ValueError:
        return []

    ranked_indices = sorted(
        range(len(best_scores)),
        key=lambda index: best_scores[index],
        reverse=True,
    )
    results = []
    for index in ranked_indices:
        score = best_scores[index]
        if score <= 0 or score < min_score:
            break
        video = videos[index]
        results.append({
            "id": video.get("id"),
            "title": video.get("title"),
            "course": video.get("course"),
            "description": video.get("description", ""),
            "search_details": VIDEO_SEARCH_DETAILS.get(str(video.get("id") or ""), ""),
            "src": video.get("src"),
            "source": video.get("source", "predefined"),
            "similarity": round(score, 4),
        })
        if len(results) >= max(0, top_k):
            break

    return results


if __name__ == "__main__":
    test_queries = [
        ("XOR logic gate and truth table", "digital-electronics"),
        ("Kirchhoff voltage law", "circuit-theory"),
        ("PN junction and depletion region", "physical-electronics"),
        ("Capacitor charging in an RC circuit", "circuit-theory"),
    ]
    for query, course in test_queries:
        print(f"\nSEARCH: {query}\nCOURSE: {course}")
        results = search_videos(query, top_k=3, course=course)
        if not results:
            print("No high-confidence match; generate a new video.")
            continue
        for result in results:
            print(f"  {result['similarity']:.4f} | {result['title']}")
