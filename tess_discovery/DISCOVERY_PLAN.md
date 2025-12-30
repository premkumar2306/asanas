# TESS Exoplanet Discovery Plan
## A Rigorous Citizen Science Approach

---

## PART 1 — STRATEGY (WHY THIS WORKS)

### Why TESS Light Curves Are the Best Citizen Dataset

**1. Volume and Accessibility**
- TESS observes ~200,000 stars per sector in 2-minute cadence
- Full-frame images (30-min cadence) cover millions more
- All data public via MAST archive within months
- No telescope, imaging equipment, or storage infrastructure required

**2. Data Quality**
- Space-based photometry (no atmosphere, weather, or day/night cycles)
- Precision down to ~100 ppm for bright stars
- 27-day sector observations provide temporal baseline
- Multi-sector overlap enables long-period planet detection

**3. Survey Design Optimized for Transits**
- Wide field of view (24° × 96°)
- Targets southern hemisphere first, then northern (full sky coverage)
- Cadence well-suited for short-period planets (P < 30 days)

### Where Automated Pipelines Fail

**1. Stellar Variability Masking**
- Stars with rotation periods near transit periods confuse algorithms
- Flares, starspots, and pulsations create false positives
- Human pattern recognition excels at distinguishing these

**2. Long-Period Planets**
- Automated searches prioritize S/N and frequency
- Planets with P > 20 days often have only 1-2 transits per sector
- Pipelines require 3+ transits for detection
- Multi-sector stitching by humans reveals these

**3. Grazing Transits**
- Shallow, asymmetric signals flagged as instrumental
- Earth-sized planets around Sun-like stars produce ~84 ppm depth
- Borderline S/N cases need human judgment

**4. Binary Star Contamination**
- Eclipsing binaries in nearby pixels contaminate apertures
- Automated pipelines often reject entire light curves
- Humans can detrend or identify blended sources

### What Kinds of Planets Humans Still Find

**Realistic Discovery Space (Ordered by Probability):**

1. **Long-period planets around small stars** (HIGHEST ODDS)
   - K/M dwarfs with P = 10-40 days
   - Larger transit depth for given planet size
   - Fewer automated searches focus here
   - Example: TOI-2257 b (P=35d, found by citizen scientists)

2. **Multi-planet systems with one known TOI**
   - Pipelines often stop after first detection
   - Additional non-transiting or marginal signals
   - Requires detrending known transit first

3. **Single-transit events**
   - Planets with P > 30 days in single sectors
   - Requires multi-sector confirmation if available
   - High false positive rate, but publishable if vetted

4. **Circumbinary planets**
   - Complex transit timing variations
   - Missed by fixed-period searches

**NOT Realistic:**
- Hot Jupiters (mostly found already)
- Planets around saturated bright stars (data quality issues)
- Planets around highly variable stars (noise dominates)

### What Realistic Success Looks Like

**Outcomes by Probability:**

1. **Planet Hunter TESS Classification (80% if diligent)**
   - Complete 30+ classifications on Zooniverse
   - Contribute to aggregate detection confidence
   - Co-authorship on annual discovery paper
   - Credit in acknowledgments

2. **Candidate Submission (10-20% with 100-star analysis)**
   - Identify 1-3 candidates passing all vetting
   - Submit to exoplanet.eu or TFOP working group
   - Follow-up observations by professionals (if compelling)
   - Possible co-authorship if confirmed

3. **Solo Discovery Paper (1-5% — requires exceptional candidate)**
   - Novel planet in unexplored parameter space
   - Multi-sector confirmation
   - Pass professional vetting (odd/even, phase curve, centroid)
   - Spectroscopic follow-up confirms planetary nature
   - YOU as first or second author

**Timeline Reality:**
- Classification work: weeks
- Candidate identification: 2-4 months
- Paper publication (if confirmed): 12-24 months

**What This Is NOT:**
- Not a guarantee of Nature paper
- Not finding Earth 2.0
- Not discovering something professionals "missed" due to incompetence
- Not instant credit or recognition

**Why It's Still Worth Doing:**
- Real contribution to science
- Learning statistical analysis, time-series data, astrophysics
- Possible co-authorship on peer-reviewed research
- Part of a successful community (Planet Hunters has 20+ discoveries)

---

## PART 2 — TARGET SELECTION (HIGH-ODDS ONLY)

### Objective
Generate a prioritized list of ~100 stars with the highest probability of harboring detectable, unconfirmed planets.

### Selection Criteria (Numeric Thresholds)

**1. Multi-Sector Coverage: ≥ 4 Sectors**
- Rationale: Increases temporal baseline for period search
- Enables 2+ transits for P < 27d planets
- Confirms signal is astrophysical, not instrumental
- TESS ecliptic poles observed for 13+ sectors

**2. Stellar Type: K5-M4 Dwarfs (Teff = 2700-4500 K)**
- Rationale: Smaller stars → larger transit depth for same planet
  - Earth-size planet around M dwarf: ~1% depth
  - Earth-size planet around Sun-like: ~0.01% depth (10× harder)
- Lower stellar noise in some cases
- Habitable zone planets have shorter periods (more transits)

**3. TESS Magnitude: 10 < Tmag < 13.5**
- Rationale:
  - Tmag < 10: Saturation risk, bleeding, data quality issues
  - Tmag > 13.5: Photon noise dominates, S/N insufficient for Earth-size
  - Sweet spot: 11-13 (precision ~200-500 ppm for 2-min cadence)

**4. Exclude Known TOIs**
- Query ExoFOP-TESS TOI catalog
- Remove any TIC ID with TOI designation
- Rationale: Focus on unexamined targets

**5. Low Contamination Ratio: < 0.1**
- From TIC "contratio" field
- Ensures flux from target, not blended neighbors

**6. Prioritization Metrics**
- Rank by number of sectors (descending)
- Secondary: brightness (brighter = better S/N)
- Tertiary: radius (smaller stars preferred)

### Implementation

See `src/1_target_selection.py` for full code.

**Output:** `data/tess_shortlist_100.csv`

Columns:
- TIC_ID
- RA, Dec
- Tmag
- Teff (K)
- Radius (R_sun)
- n_sectors
- sector_list

---

## PART 3 — DATA INGESTION

### Workflow Per Target

1. **Download all available sectors** (lightkurve)
2. **Stitch light curves** (handle sector gaps)
3. **Remove outliers** (cosmic rays, momentum dumps)
4. **Normalize flux** (mean = 1, preserves transit depth)
5. **Detrend long-term variability** (preserve transit timescales)

### Why Each Step Matters

**Stitching:**
- TESS orbits in 13.7-day increments; 2 orbits = 1 sector
- Momentum dumps cause ~1-day data gaps
- Sectors have ~2-day gaps between
- Naive concatenation introduces discontinuities

**Outlier Removal:**
- Cosmic ray hits: single-point spikes
- Spacecraft jitter: correlated with thruster firing times
- Standard: sigma-clipping at 5σ

**Normalization:**
- Raw flux in electrons/sec
- Transit depth is ΔF/F (fractional)
- Normalize to median = 1.0

**Detrending:**
- Stellar rotation, star spots: timescale ~days to weeks
- Transits: timescale ~1-6 hours
- Use Savitzky-Golay filter or spline (window ~0.5-1 day)
- DO NOT overfit (destroys transit signal)

### Code

See `src/2_data_ingestion.py`

**Output:** Cleaned light curve object per star (saved as FITS or pickle)

---

## PART 4 — TRANSIT SEARCH (CORE DISCOVERY LOGIC)

### Box Least Squares (BLS) Overview

**What It Does:**
- Tests thousands of periodic box-shaped signals
- Finds period that maximizes transit depth S/N
- Returns period, epoch, duration, depth

**Why BLS, Not Autocorrelation:**
- Optimized for transit geometry
- Robust to noise
- Standard in exoplanet science (Kovács+ 2002, Hippke & Heller 2019)

### Period Search Bounds

**Minimum Period: 0.5 days**
- Rationale: Ultra-short period planets rare, tidal decay
- Shorter periods → higher false positive rate (stellar pulsations)

**Maximum Period: 0.9 × baseline**
- For 4 sectors (108 days): P_max ≈ 40 days
- For 13 sectors (351 days): P_max ≈ 100 days
- Rationale: Need at least 2 transits for confident detection

**Frequency Resolution:**
- Oversample by factor ~10-50
- Balance: finer grid = slower but more complete

### Peak Identification

1. Run BLS over full period range
2. Identify top 5 peaks in power spectrum
3. For each peak:
   - Fold light curve at that period
   - Compute transit depth, duration, S/N
   - Generate diagnostic plot

### Diagnostic Plots

For each candidate period:
1. **BLS periodogram** (power vs. period)
2. **Folded light curve** (phase = 0 at transit center)
3. **Odd vs. even transits** (separate folding)
4. **Full unfolded light curve** (transits marked)

### Code

See `src/3_transit_search.py`

**Output:**
- BLS results table (top 5 periods per star)
- Diagnostic plots in `output/{TIC_ID}/`

---

## PART 5 — VETTING (MOST IMPORTANT)

### Objective
Eliminate false positives while retaining real candidates. The majority of initial detections are NOT planets.

### False Positive Categories

1. **Eclipsing binaries** (most common)
2. **Background eclipsing binaries** (blended in aperture)
3. **Stellar variability** (spots, pulsations)
4. **Systematic noise** (spacecraft artifacts)

### Vetting Checklist (Automated + Manual)

#### Test 1: Odd/Even Transit Consistency
**What:** Fold odd transits separately from even transits.
**Expected (planet):** Both depths match within 2σ.
**Reject if:** Depths differ by > 3σ (indicates eclipsing binary with ellipsoidal variation or contamination).

**Automated:** Compare depth_odd / depth_even.
**Threshold:** 0.7 < ratio < 1.3 → PASS

---

#### Test 2: Transit Shape (U vs. V)
**What:** Measure ingress/egress sharpness.
**Expected (planet):** U-shaped (finite impact parameter, limb darkening).
**Reject if:** V-shaped (grazing binary, rapid stellar rotation).

**Automated:** Fit trapezoid model; check T14/T23 ratio.
**Threshold:** 1.1 < T14/T23 < 1.5 → PASS (wider window for grazing planets)

---

#### Test 3: Depth Limits
**What:** Check if depth is physically plausible.
**Reject if:**
- Depth > 1% around Sun-like star (likely stellar eclipse)
- Depth > 10% (definite binary)
- Depth < S/N threshold (noise fluctuation)

**Automated:** depth < 0.01 for Teff > 5000 K

---

#### Test 4: Secondary Eclipse Search
**What:** Search for eclipse at phase = 0.5 (planet's backside transit).
**Expected (planet):** No secondary (or very faint thermal emission for hot Jupiters).
**Reject if:** Secondary depth > 20% of primary (stellar companion).

**Automated:** Fold at phase=0.5, measure depth, compare to primary.
**Threshold:** secondary/primary < 0.2 → PASS

---

#### Test 5: Periodicity Check
**What:** Verify transit times follow strict ephemeris.
**Expected (planet):** Linear ephemeris T_n = T_0 + n × P.
**Reject if:** O-C (observed minus calculated) shows large scatter (indicates two different periods blended).

**Automated:** Fit transit times, compute χ² / dof.
**Threshold:** χ² / dof < 3 → PASS

---

#### Test 6: Multi-Sector Consistency
**What:** Check that signal appears in all sectors.
**Reject if:** Signal only in one sector (likely instrumental).

**Manual Check:** Visually inspect per-sector light curves.

---

#### Test 7: Centroid Motion (If TESS FFI Data Available)
**What:** Check if source of dimming moves between in-transit and out-of-transit.
**Expected (planet):** Centroid stays on target.
**Reject if:** Centroid shifts > 2 pixels (background eclipsing binary).

**Requires:** FFI pixel-level data (not available for all targets in 2-min cadence).
**Action:** Flag for follow-up if passed other tests.

---

### Decision Rules

**REJECT:**
- Fails any of Tests 1, 2, 4, 5
- Depth > 10%
- Only 1 observed transit

**FLAG (needs manual review):**
- Passes all automated tests but marginal S/N (< 7)
- Grazing geometry (high impact parameter)
- Single-sector data only (mark for future multi-sector confirmation)

**KEEP (strong candidate):**
- Passes all automated tests
- S/N > 7
- At least 2 transits observed
- Consistent across sectors

### Code

See `src/4_vetting.py`

**Output:**
- Vetting report per candidate (JSON)
- Status: REJECT / FLAG / KEEP

---

## PART 6 — OUTPUT & RANKING

### Quality Score (0-100)

Weighted formula:
```
Score = 30 × (S/N / 15) +
        20 × (n_transits / 5) +
        20 × (1 if odd/even_pass else 0) +
        15 × (1 if secondary_pass else 0) +
        10 × (n_sectors / 10) +
         5 × (1 if shape_pass else 0)
```

Clamp S/N contribution at 15 (higher doesn't add more points).

### Output Table

Columns (sorted by Score descending):
- Rank
- TIC_ID
- Period (days)
- Epoch (BJD)
- Depth (ppm)
- Duration (hours)
- S/N
- n_transits
- n_sectors
- odd_even_ratio
- secondary_depth_ratio
- Status (KEEP/FLAG/REJECT)
- Score

**File:** `output/ranked_candidates.csv`

### Per-Candidate Folder

For top 10 candidates, create `candidates/{TIC_ID}/`:
- `summary.md` (narrative description)
- `folded_lc.png` (phase-folded light curve)
- `odd_even.png` (odd vs. even transits)
- `periodogram.png` (BLS power spectrum)
- `full_lc.png` (unfolded with transits marked)
- `vetting_report.json` (all test results)

### Code

See `src/5_ranking.py`

---

## PART 7 — CREDIT & SUBMISSION PATH

### Submission Options

#### Option 1: Planet Hunters TESS (Zooniverse) — RECOMMENDED FOR BEGINNERS

**Process:**
1. Create account at zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess
2. Complete classification tutorial
3. Classify light curves (mark potential transits)
4. After 30+ classifications, you're eligible for co-authorship on annual discovery papers

**Evidence Required:**
- None beyond classifications (team handles vetting)

**Credit:**
- Co-author on discovery papers (e.g., Eisner+ 2021, 2022)
- Listed in acknowledgments
- Your classifications contribute to ML training sets

**Timeline:**
- Immediate (can start today)
- Papers published annually

---

#### Option 2: ExoFOP-TESS Community TOI Submission — INTERMEDIATE

**Process:**
1. Register for ExoFOP-TESS account (exofop.ipac.caltech.edu/tess)
2. Upload your vetting report + plots
3. Submit as "Community TOI" (CTOI)
4. TESS Follow-up Observing Program (TFOP) reviews
5. If compelling, target added to follow-up queue

**Evidence Required:**
- BLS periodogram
- Phase-folded light curve
- Odd/even transit comparison
- Vetting table (pass/fail per test)
- Summary PDF (1-2 pages)

**Credit:**
- If confirmed by follow-up: co-author on discovery paper
- CTOI credited to your name in ExoFOP database

**Timeline:**
- Submission: after you have 1+ strong candidates
- Review: 2-4 weeks
- Follow-up: 6-18 months (if prioritized)

---

#### Option 3: Direct Paper Submission — ADVANCED (RARE)

**When Appropriate:**
- You have multi-sector confirmation (≥3 transits)
- Passed ALL vetting tests
- Novel parameter space (e.g., long-period planet around M dwarf)
- RV or imaging follow-up already obtained (requires collaboration)

**Process:**
1. Write manuscript (MNRAS, AJ, A&A format)
2. Contact professional astronomer for co-authorship (REQUIRED)
   - They will perform independent vetting
   - Often provide RV confirmation or high-res imaging
   - Guide you through peer review
3. Submit to journal

**Evidence Required:**
- Publication-quality figures
- Transit timing table
- Stellar parameter analysis
- False positive probability calculation (Vespa, TRICERATOPS)
- Discussion of formation/evolution context

**Credit:**
- First or second author (if you led analysis)

**Timeline:**
- 12-24 months from submission to publication

---

### What NOT to Claim

**DO NOT:**
- Call anything a "confirmed planet" without spectroscopic follow-up
- Overstate significance ("habitable", "Earth twin")
- Claim detection without passing all vetting tests
- Submit to press before peer review
- Bypass professional collaboration (Option 3 requires co-authors)

**DO:**
- Use "candidate" language
- Report S/N and uncertainties
- Acknowledge limitations
- Share data and methods
- Give credit to TESS team, lightkurve developers, etc.

---

### Submission Checklist Template

```markdown
## Candidate Summary

**TIC ID:** [ID]
**Period:** [X.XX ± 0.XX] days
**Epoch:** [XXXX.XXXX ± 0.XXXX] BJD
**Depth:** [XXX ± XX] ppm
**Duration:** [X.XX ± 0.XX] hours
**Number of Transits:** [N]
**Sectors:** [list]

## Vetting Results

- [ ] Odd/Even Consistency: PASS (ratio = X.XX)
- [ ] Transit Shape: U-shaped (T14/T23 = X.XX)
- [ ] Depth Plausible: PASS (< 1% for stellar type)
- [ ] No Secondary Eclipse: PASS (< 20% of primary)
- [ ] Ephemeris Linear: PASS (χ²/dof = X.XX)
- [ ] Multi-Sector: PASS (appears in [N] sectors)

## Signal-to-Noise

**S/N:** [XX.X]

## Stellar Parameters (from TIC)

- Teff: [XXXX ± XX] K
- Radius: [X.XX ± 0.XX] R_sun
- Mass: [X.XX ± 0.XX] M_sun (estimated)
- Tmag: [XX.X]

## Figures Attached

1. folded_lc.png
2. odd_even.png
3. periodogram.png
4. full_lc.png

## Notes

[Any additional context, alternative periods considered, etc.]
```

---

## PART 8 — ODDS & EXPECTATIONS

### Expected Hit Rate

**Per 100 Stars Analyzed:**

**Scenario A: Conservative (Recommended Assumptions)**
- BLS detections (any periodic signal): 15-25 stars
- Pass initial vetting (odd/even, shape): 3-8 stars
- Pass full vetting (all tests): 1-3 stars
- Known planets missed by TOI list: 0-1 stars
- **New candidate planets: 0-2 stars**

**Scenario B: Optimistic (Best-Case, Unlikely)**
- BLS detections: 30 stars
- Pass full vetting: 5 stars
- **New candidates: 3-5 stars**

**Scenario C: Pessimistic (Possible)**
- BLS detections: 10 stars
- Pass full vetting: 0 stars
- **New candidates: 0 stars**

**Why Low Numbers?**
- TESS has been operational since 2018 (7+ years of automated searches)
- Most bright, short-period planets already found
- You're searching for marginal signals or long-period planets
- False positive rate is high without professional follow-up

---

### Time Investment

**Per Star (Full Analysis):**
- Data download: 2-5 min
- Preprocessing: 5-10 min
- BLS search: 5-15 min (depending on period grid)
- Vetting (if candidate found): 20-60 min
- **Total per star with candidate: ~1 hour**
- **Total per star without candidate: ~15 min**

**For 100 Stars:**
- Assuming 20 candidates flagged: 20 × 60 min + 80 × 15 min = 40 hours
- **Realistic timeline: 30-60 hours over 2-4 weeks**

---

### Outcomes by Timeline

**After 30 Days (Part-Time, ~20 Hours):**
- 30-50 stars analyzed
- 5-10 BLS detections
- 1-2 candidates passing vetting
- **Action:** Submit best candidate to Planet Hunters or ExoFOP
- **Learning:** You now understand transit photometry, false positives, BLS

**After 60 Days (~40 Hours):**
- 80-100 stars analyzed
- 10-20 BLS detections
- 2-4 candidates passing vetting
- **Action:** Submit 1-2 CTOIs to ExoFOP, continue Planet Hunters classification
- **Outcome:** Possible TFOP follow-up initiated (if compelling)

**After 90 Days (~60 Hours):**
- 100-150 stars analyzed
- Full shortlist complete
- 3-6 candidates passing vetting
- **Action:**
  - If 1+ candidate has high S/N + multi-sector: write draft paper, contact professional for collaboration
  - If candidates marginal: continue Planet Hunters, wait for new TESS sectors
- **Outcome:** Co-authorship on Planet Hunters paper (annual cycle), or possible discovery paper in 12-18 months

---

### Likely Outcomes (Brutally Honest)

**80% Probability:**
- You find signals, but all are false positives or known planets
- You contribute to Planet Hunters classifications
- You learn exoplanet science deeply
- You are listed in acknowledgments or as co-author on annual Planet Hunters paper
- **This is still a success** (real scientific contribution)

**15% Probability:**
- You find 1-2 candidates that are genuine but low-priority for follow-up
- You submit to ExoFOP
- Candidates sit in queue for years (follow-up time is limited)
- You gain experience for next iteration
- Possible co-authorship if someone else confirms later

**5% Probability:**
- You find a compelling candidate (long-period, good S/N, novel)
- TFOP prioritizes follow-up
- RV or high-res imaging confirms planetary nature
- You are co-author on discovery paper
- **This is exceptional and should not be expected**

**<1% Probability:**
- You find something truly novel (e.g., first planet in new regime)
- You lead the discovery paper with professional mentorship
- First-author publication in major journal
- **Do not plan for this outcome**

---

### What You WILL Learn (Guaranteed)

1. Time-series data analysis
2. Statistical significance testing
3. Fourier methods, periodograms
4. Astrophysical false positives
5. Python scientific stack (astropy, lightkurve, numpy)
6. Transit photometry theory
7. How professional exoplanet science works
8. Collaboration and submission processes

**This alone justifies the effort**, regardless of discovery outcomes.

---

### When to Pivot

**If After 100 Stars You Have Zero Candidates:**
- Review vetting criteria (possibly too strict)
- Expand target selection (fainter stars, fewer sectors)
- Focus on Planet Hunters classifications (aggregate detection)
- Consider analyzing known TOIs for additional planets

**If After 100 Stars You Have 10+ Candidates:**
- Your vetting is too lenient (many will be false positives)
- Tighten odd/even test
- Add secondary eclipse requirement
- Manually inspect all before submission

---

### Final Reality Check

**You are competing with:**
- MIT/NASA automated pipelines
- Professional teams with dedicated computing
- Machine learning algorithms trained on millions of light curves
- Follow-up networks with decades of experience

**You have advantages in:**
- Time to manually inspect marginal cases
- Ability to stitch multi-year baselines
- Pattern recognition for unusual signals
- Willingness to check "boring" stars pros skip

**Success means:**
- Contributing to the field, even if small
- Learning rigorous data analysis
- Possible co-authorship
- NOT becoming famous overnight

---

This is hard, success is rare, but when it happens, it's real science with your name on it.

Start with Part 2 (target selection). Run the code. See what you find.
