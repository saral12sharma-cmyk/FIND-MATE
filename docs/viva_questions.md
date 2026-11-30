# FindMate — Viva Voce Preparation Guide (BTech CSE)

This guide provides direct, articulate answers to common technical questions asked by external examiners and faculty during project presentation and viva examinations.

---

## 1. Project Overview & Problem Statement
- **Examiner Question**: *What is FindMate and what real-world problem does it solve?*
- **Candidate Answer**:
  "FindMate is an AI-powered lost and found property recovery system designed for university campuses, airports, and transit stations. In traditional systems, lost property registries are disorganized, and owners must manually search hundreds of text descriptions or rely on manual inspection. FindMate solves this by using natural language processing (TF-IDF vectorization and cosine similarity) alongside multi-factor heuristics (category agreement, location overlap, and date proximity) to automatically rank and present high-probability matching pairs with explainable factors."

---

## 2. Technology Stack Rationale
- **Examiner Question**: *Why did you choose Python Flask and React Vite instead of other frameworks?*
- **Candidate Answer**:
  - **Python + Flask**: Python is the premier language for machine learning and scientific computing. Flask offers a lightweight, flexible REST API micro-framework without the heavy ORM or boilerplate of Django, allowing tight integration with Scikit-learn, Pandas, and NumPy.
  - **React + Vite**: Vite offers near-instantaneous hot module replacement (HMR) and fast production builds. React's component-based model allows reusable cards, dynamic status badges, and interactive Chart.js visualizations.
  - **SQLite + SQLAlchemy**: SQLite provides self-contained, zero-configuration local persistence that works immediately out of the box without requiring external database servers, while SQLAlchemy provides robust object-relational mapping.

---

## 3. Machine Learning & Mathematical Fundamentals
- **Examiner Question**: *Explain what TF-IDF does and why you applied sublinear scaling.*
- **Candidate Answer**:
  "TF-IDF stands for Term Frequency - Inverse Document Frequency.
  - **Term Frequency (TF)** measures how often a word occurs in a specific description.
  - **Inverse Document Frequency (IDF)** measures how rare or distinctive that word is across the entire corpus. Common words like 'the' or 'lost' get low IDF weights, while specific words like 'AirPods' or 'ThinkPad' get high IDF weights.
  - **Sublinear TF**: Instead of raw count, we apply $1 + \ln(\text{count})$, which prevents an overly verbose report containing repeated words from dominating the similarity computation."

- **Examiner Question**: *Why did you choose Cosine Similarity over Euclidean Distance?*
- **Candidate Answer**:
  "Euclidean distance is sensitive to vector magnitude (document length). A 50-word report and a 10-word report about the same item would have a large Euclidean distance simply because of length difference. In contrast, Cosine Similarity measures the cosine of the angle between two vectors:
  $$\cos(\theta) = \frac{u \cdot v}{\|u\|_2 \|v\|_2}$$
  This is scale-invariant and bounded between 0 and 1, focusing strictly on semantic word orientation rather than description verbosity."

- **Examiner Question**: *Why is your system a hybrid scoring model rather than just pure text similarity?*
- **Candidate Answer**:
  "Text alone can be ambiguous. For example, two reports might mention 'black' and 'case', but one is an iPhone and one is sunglasses. By incorporating:
  1. Text Similarity (55%)
  2. Category Agreement (20%)
  3. Location Overlap (15%)
  4. Date Proximity (10%)
  the model avoids false matches and rewards items found at the same transit gate or campus hall shortly after the lost date."

---

## 4. Data Integrity & Ethical Considerations
- **Examiner Question**: *Did you train your model on real-world matched pairs?*
- **Candidate Answer**:
  "This is a crucial data integrity point: public real-world datasets, such as the Airports Authority of India (AAI) portal dataset, contain records of found property, but they do NOT contain ground-truth verified links matching lost items to found items. 
  Therefore:
  1. For candidate retrieval and ranking, we use unsupervised TF-IDF + Cosine similarity.
  2. For the optional second-stage Logistic Regression model, we evaluated it strictly on explicitly marked synthetic benchmark pairs to prevent data leakage and avoid misleading real-world claims."

- **Examiner Question**: *Why do you mask claimant and finder phone numbers on candidate cards?*
- **Candidate Answer**:
  "To protect personal privacy and prevent social engineering or fraudulent claims. The candidate card displays item attributes, match percentages, and custody deposit desk locations. Handover and claim verification occur through designated campus or transit security officers."

---

## 5. System Execution Summary
- **Backend Port**: `http://127.0.0.1:5000`
- **Frontend Port**: `http://localhost:3000`
- **ML Algorithm**: TF-IDF (1, 2 n-grams) + Cosine Similarity + Multi-Factor Linear Model
- **Optional Supervised Classifier**: Logistic Regression with Standard Scaler
- **Database**: SQLite `instance/findmate.db`
