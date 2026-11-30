# FindMate — Machine Learning Matching Pipeline & Mathematical Formulations

This document provides a thorough explanation of the mathematical foundations, preprocessing techniques, and ranking algorithms employed by FindMate.

---

## 1. Pipeline Overview Diagram

```mermaid
flowchart LR
    A["Raw Lost & Found Reports"] --> B["Text Normalization & Synonyms"]
    B --> C["Rich Document Representation"]
    C --> D["TF-IDF Vectorizer (1,2-grams)"]
    D --> E["Cosine Similarity Matrix"]
    E --> F["Category & Location Overlap"]
    F --> G["Exponential Date Decay"]
    G --> H["Hybrid Multi-Factor Scoring"]
    H --> I["Ranked Candidate Cards & Explanations"]
```

---

## 2. Text Normalization & Category Standardization
- **Text Cleaning**:
  All textual inputs are lowercased, punctuation stripped, and multi-spaces collapsed while preserving alphanumeric model identifiers (e.g. `iPhone 14 Pro`, `M2`, `QC45`).
- **Category Standardization**:
  Raw categories are mapped to canonical controlled vocabulary using a synonym taxonomy:
  $$\text{Synonyms}(\text{"Electronics"}) = \{\text{"phone"}, \text{"mobile"}, \text{"laptop"}, \text{"charger"}, \text{"airpod"}, \dots\}$$
  If the raw category is missing, the fallback name and description are inspected.

---

## 3. Rich Document Synthesis
High-salience attributes are emphasized by term replication:
$$\text{Doc}(item) = \text{Name} \oplus \text{Name} \oplus \text{Brand} \oplus \text{Brand} \oplus \text{Color} \oplus \text{Category} \oplus \text{Description} \oplus \text{Location}$$
This ensures discriminative tokens receive higher frequency weights in the document vector.

---

## 4. TF-IDF Formulation

### Term Frequency (Sublinear Scaling)
Standard term frequency rewards long, repetitive descriptions disproportionately. FindMate uses **sublinear term frequency scaling**:
$$TF(t, d) = \begin{cases} 1 + \ln(count(t, d)) & \text{if } count(t, d) > 0 \\ 0 & \text{otherwise} \end{cases}$$

### Inverse Document Frequency (Smooth IDF)
Given total corpus documents $N = |D|$:
$$IDF(t) = \ln\left(\frac{1 + N}{1 + DF(t)}\right) + 1$$
where $DF(t)$ is the number of documents containing term $t$.

### Vector Normalization
Each document vector $v$ is normalized to unit Euclidean length ($\|v\|_2 = 1$):
$$\|v\|_2 = \sqrt{\sum_{i=1}^M v_i^2}$$

---

## 5. Cosine Similarity Calculation
Given the normalized query vector $u$ (lost item) and candidate vector $v$ (found item):
$$\text{CosineSim}(u, v) = \frac{u \cdot v}{\|u\|_2 \|v\|_2} = \sum_{i=1}^M u_i v_i$$
Range: $[0, 1]$. Cosine similarity measures angle alignment regardless of text length.

---

## 6. Multi-Factor Scoring Heuristics

### A. Category Agreement ($S_{cat}$)
$$S_{cat} = \begin{cases} 
1.0 & \text{if } \text{Category}_{lost} = \text{Category}_{found} \\
0.5 & \text{if either category is 'Other' or broad} \\
0.2 & \text{if distinct (handles human misclassification)}
\end{cases}$$

### B. Location Proximity ($S_{loc}$)
Tokenized Jaccard similarity plus substring containment:
$$J(L_1, L_2) = \frac{|T(L_1) \cap T(L_2)|}{|T(L_1) \cup T(L_2)|}$$
$$S_{loc} = \min(1.0, J(L_1, L_2) + \text{bonus}_{sub})$$
Neutral fallback $0.5$ if location is omitted.

### C. Date Plausibility ($S_{date}$)
Given $\Delta d = d_{found} - d_{lost}$:
$$S_{date} = \begin{cases}
e^{-0.04 \Delta d} & \text{if } \Delta d \ge 0 \\
e^{-0.25 |\Delta d|} & \text{if } -5 \le \Delta d < 0 \text{ (minor memory discrepancy)} \\
0.10 & \text{if } \Delta d < -5
\end{cases}$$

---

## 7. Hybrid Linear Weighted Sum
$$S_{overall} = w_{text} S_{text} + w_{cat} S_{cat} + w_{loc} S_{loc} + w_{date} S_{date}$$

Default Weights (Configurable at runtime):
- $w_{text} = 0.55$ (55%)
- $w_{cat} = 0.20$ (20%)
- $w_{loc} = 0.15$ (15%)
- $w_{date} = 0.10$ (10%)
- Total: $\sum w_i = 1.0$

Score is scaled to $[0, 100\%]$ with transparent factor attribution.
