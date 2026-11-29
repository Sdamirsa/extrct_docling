<!-- noise picture: classifier:logo -->

<!-- noise picture: classifier:logo -->

<!-- noise picture: classifier:logo -->

Synthetic Journal of Cardiac Testing · Synth J Card Test. 2026;3(2):101-105 · DOI: none (fictional journal)

SYNTHETIC TEST DOCUMENT: all names, data, results and references are invented. Public domain (CC0-1.0).

ORIGINAL RESEARCH · SYNTHETIC

# Detecting reduced left ventricular ejection fraction from the 12-lead electrocardiogram: two invented scores in a synthetic cohort

Mara Testwell¹*, Ilan Sampleton², Nora Fixture¹ and Theo Dummond²

- ¹ Department of Imaginary Cardiology, Placeholder University Hospital, Nowhereton
- ² Institute for Synthetic Signals, Fictional Institute of Technology, Nowhereton

* Correspondence: mara.testwell@example.org

Received 3 March 2026 · Accepted 9 July 2026 · Published 29 November 2026 (invented dates)

## Abstract

Background: Reduced left ventricular ejection fraction (LVEF) often goes unrecognised until symptoms appear. We describe two invented scores that read the 12-lead electrocardiogram (ECG) and report their performance in a synthetic cohort created for software testing.

Methods: Of 1,024 invented adults assessed, 610 were enrolled and split into a derivation cohort (n = 412) and a validation cohort (n = 198). Model A used the ECG alone; Model B added age, sex and three clinical variables. Discrimination was summarised by the area under the receiver operating characteristic curve (AUC).

Results: In the validation cohort, Model B reached an AUC of 0.92 against 0.82 for Model A, with a sensitivity of 80.6% and a specificity of 93.8% for LVEF ≤ 40%. Three-class agreement with echocardiography was 80.8%.

Conclusions: In this synthetic test document, adding clinical variables to an ECG score improved discrimination. No result here describes real patients.

Keywords: electrocardiogram; ejection fraction; screening; synthetic test document

## 1 Introduction

Heart failure with reduced ejection fraction is common, costly and frequently detected late. Echocardiography remains the reference test for left ventricular function, but it needs trained staff, dedicated equipment and an appointment that many patients in primary care never receive. The electrocardiogram, by contrast, is cheap, quick and already recorded at most clinical encounters, which makes it an attractive first step in a screening pathway [1, 2].

Several groups have described scores that estimate left ventricular function from ECG features or from the raw waveform [3-5]. Their reported discrimination varies widely between settings, and few reports state how a score behaves across sites, age groups or over follow-up. These are exactly the questions a health system asks before it adopts a new test.

This article is a synthetic test document. Its cohort, scores and results were invented to give document-conversion software a realistic two-column article with known content. Within that frame, we describe two scores: Model A, which reads the ECG alone, and Model B, which adds five routinely available clinical variables. We report their discrimination, their three-class agreement with echocardiography, their behaviour across 42 invented sites and the course of LVEF over twelve months of follow-up [6].

## 2 Methods

### 2.1 Study design and participants

The invented study enrolled adults referred for a resting ECG at 42 sites in six regions, labelled A to F, between January 2023 and June 2024. Adults aged 18 years or older were eligible when a transthoracic echocardiogram had been or would be recorded within 30 days of the ECG. Participants were excluded when no digital ECG was stored, when no echocardiogram fell within the 30-day window or when they declined consent. The flow of participants is shown in Fig. 1.

Figure 1. Flow of participants through the study (synthetic data).

![](images/picture_004.png)

<!--<annotation kind="description">-->The image is a flowchart that outlines the process of participant selection and analysis in a study. Initially, 1,024 individuals were assessed for eligibility. Out of these, 414 were excluded due to reasons such as no stored digital ECG (187), no echocardiogram within 30 days (151), and declined consent (76). This left 610 participants who were enrolled and randomly assigned to two groups. The derivation cohort consisted of 412 participants, of which 7 were excluded due to poor signal quality, leaving 405 participants analyzed. The validation cohort had 198 participants, with none excluded, resulting in 198 participants analyzed. The flowchart visually represents the progression and filtering of participants through the study's phases.<!--<annotation/>-->

Enrolled participants were assigned at random, in a ratio of two to one, to a derivation cohort and a validation cohort. Seven derivation recordings were later excluded for poor signal quality, leaving 405 participants for derivation and 198 for validation. Site staff were unaware of the score results when echocardiograms were reported.

### 2.2 ECG acquisition

ECGs were recorded at rest in the supine position with a standard 12-lead configuration at 500 samples per second, a paper speed of 25 mm/s and a gain of 10 mm/mV. Recordings were stored as digital waveforms and printed as reports for review; a representative synthetic recording in sinus rhythm at 75 beats per minute is shown in Fig. 2. Signals were filtered with a 0.5-40 Hz band-pass filter before feature extraction, and recordings with lead reversal or more than two seconds of artefact were flagged for manual review.

Figure 2. Synthetic 12-lead ECG in sinus rhythm at 75 beats per minute, with a lead II rhythm strip (25 mm/s, 10 mm/mV). The waveform was generated, not recorded.

![](images/picture_005.png)

<!--<annotation kind="description">-->The image displays a 12-lead electrocardiogram (ECG or EKG) reading. It shows the electrical activity of the heart from multiple perspectives, which are standard leads in ECG:

- The top row includes leads I, II, and III, which are limb leads.
- The middle row includes leads aVR, aVL, and aVF, which are augmented vector leads.
- The bottom row includes leads V1 to V6, which are precordial leads.

The ECG tracing indicates a regular rhythm with a heart rate of approximately 70 beats per minute. The P waves, QRS complexes, and T waves are visible, showing the normal electrical conduction of the heart. The bottom of the ECG sheet also includes a note indicating the paper speed (25 mm/s), the scale (10 mm per 0.1 second), and the frequency range (0.5-60 Hz). The ECG is described as<!--<annotation/>-->

### 2.3 Echocardiography

LVEF was measured by the biplane method of discs by sonographers blinded to the ECG. Participants were classed as having normal LVEF (≥ 50%), mildly reduced LVEF (41-49%) or reduced LVEF (≤ 40%). The binary outcome of the main analysis was reduced LVEF; the three-class label was used for the agreement analysis.

### 2.4 Model development

Model A was an invented convolutional network that takes the eight independent leads of the ECG as input and returns the probability of reduced LVEF. Model B combined the output of Model A with age, sex, body mass index, hypertension and diabetes mellitus in a logistic regression. Both models were fitted in the derivation cohort only; thresholds were fixed before the validation cohort was examined, at the point that maximised Youden's index in derivation.

### 2.5 Imaging substudy

A subset of sites recorded cardiac magnetic resonance imaging. To check the image-processing pipeline independently of patient data, every scanner first reconstructed a digital head phantom computed from ten ellipses (Fig. 7). The phantom has a known geometry, so any distortion in the processed image can be attributed to the pipeline rather than to the subject.

### 2.6 Statistical analysis

Continuous variables are reported as mean (standard deviation) or median (interquartile range), and categorical variables as counts and percentages. Discrimination was summarised by the AUC with 95% confidence intervals from 2,000 bootstrap samples. Sensitivity, specificity and predictive values were computed at the prespecified thresholds. Three-class agreement was the proportion of participants on the diagonal of the confusion matrix. Repeated LVEF measurements were described by visit and predicted risk group without formal modelling. All analyses are invented; no statistical software was run on patient data.

## 3 Results

### 3.1 Participants

Of 1,024 adults assessed for eligibility, 414 were excluded: 187 had no stored digital ECG, 151 had no echocardiogram within 30 days and 76 declined consent. The derivation and validation cohorts were similar in age, sex and comorbidity, as Table 1 shows. Reduced LVEF was present in 74 participants (18.3%) in derivation and 36 (18.2%) in validation.

Table 1. Baseline characteristics of the derivation and validation cohorts (synthetic data).

| Characteristic                 | Derivation (n = 405)   | Validation (n = 198)   |
|--------------------------------|------------------------|------------------------|
| Age, years, mean (SD)          | 63.4 (12.1)            | 62.8 (12.6)            |
| Female sex                     | 182 (44.9)             | 91 (46.0)              |
| BMI, kg/m², mean (SD)          | 27.6 (4.8)             | 27.9 (5.1)             |
| Hypertension                   | 221 (54.6)             | 104 (52.5)             |
| Diabetes mellitus              | 97 (24.0)              | 45 (22.7)              |
| Atrial fibrillation            | 58 (14.3)              | 27 (13.6)              |
| LVEF, %, mean (SD)             | 52.1 (11.8)            | 51.7 (12.2)            |
| LVEF ≤ 40%                     | 74 (18.3)              | 36 (18.2)              |
| QRS duration, ms, median (IQR) | 98 (88-112)            | 97 (87-110)            |

Values are n (%) unless stated otherwise. SD, standard deviation; IQR, interquartile range; BMI, body mass index; LVEF, left ventricular ejection fraction.

### 3.2 Discrimination

In the validation cohort, Model B discriminated reduced from preserved or mildly reduced LVEF better than Model A (Fig. 3). The AUC was 0.92 for Model B and 0.82 for Model A; the clinical variables alone reached 0.71. At the prespecified threshold, Model B had a sensitivity of 80.6% and a specificity of 93.8%, against 72.2% and 90.1% for Model A (Table 2).

Figure 3. Receiver operating characteristic curves of Model A and Model B for reduced LVEF (≤ 40%) in the validation cohort (n = 198).

![](images/picture_006.png)

<!--<annotation kind="description">-->The image is a Receiver Operating Characteristic (ROC) curve graph comparing the performance of two models. The x-axis represents 1 - specificity, ranging from 0.0 to 1.0, and the y-axis represents sensitivity, also ranging from 0.0 to 1.0. There are three curves plotted: a solid blue line for Model B (ECG + clinical) with an Area Under the Curve (AUC) of 0.92, a dashed orange line for Model A (ECG only) with an AUC of 0.82, and a dotted gray line representing chance with an AUC of 0.50. The solid blue line for Model B is positioned above the dashed orange line for Model A, indicating that Model B has better performance. The dotted gray line for chance serves as a baseline, showing the performance of a random classifier.<!--<annotation/>-->

Table 2. Diagnostic performance for reduced LVEF (≤ 40%) in the validation cohort (n = 198).

| Model                    | AUC (95% CI)     |   Sens, % |   Spec, % |   F1 |
|--------------------------|------------------|-----------|-----------|------|
| Model A (ECG only)       | 0.82 (0.76-0.87) |      72.2 |      90.1 | 0.67 |
| Model B (ECG + clinical) | 0.92 (0.87-0.96) |      80.6 |      93.8 | 0.77 |
| Clinical score only      | 0.71 (0.63-0.79) |      61.1 |      84.0 | 0.52 |

AUC, area under the receiver operating characteristic curve; CI, confidence interval; Sens, sensitivity; Spec, specificity. The clinical score used age, sex, BMI, hypertension and diabetes mellitus.

### 3.3 Three-class agreement

The three-class confusion matrix of Model B against echocardiography is shown in Fig. 4. Of 198 participants, 160 (80.8%) were placed in the correct class. Most errors were between adjacent classes: 12 participants with normal LVEF were labelled mildly reduced, and 9 with mildly reduced LVEF were labelled normal. Only 2 participants with reduced LVEF were labelled normal.

Table 3. Participants and performance of Model B by site (derivation and validation cohorts combined, n = 603; synthetic data).

| Site          | Region   | n     | Age, years, mean (SD)   | Female, %   | Model B performance, % - Sens   | Model B performance, % - Spec   | Model B performance, % - PPV   | Model B performance, % - NPV   |
|---------------|----------|-------|-------------------------|-------------|---------------------------------|---------------------------------|--------------------------------|--------------------------------|
| S01           | A        | 11    | 58.9 (11.0)             | 48.7        | 90.4                            | 96.4                            | 56.3                           | 97.4                           |
| S02           | A        | 13    | 61.6 (12.5)             | 38.9        | 88.3                            | 84.6                            | 60.2                           | 92.0                           |
| S03           | A        | 15    | 58.1 (13.1)             | 47.4        | 73.1                            | 88.5                            | 69.5                           | 96.6                           |
| S04           | A        | 15    | 66.8 (11.8)             | 53.7        | 83.8                            | 88.7                            | 55.8                           | 98.0                           |
| S05           | A        | 14    | 65.3 (13.3)             | 49.6        | 94.2                            | 95.1                            | 76.4                           | 94.3                           |
| S06           | A        | 17    | 65.1 (12.8)             | 49.4        | 90.5                            | 89.1                            | 83.7                           | 96.2                           |
| S07           | A        | 10    | 58.2 (11.5)             | 40.7        | 73.2                            | 88.3                            | 71.9                           | 92.2                           |
| S08           | B        | 16    | 59.1 (13.9)             | 54.0        | 86.4                            | 94.3                            | 57.2                           | 95.8                           |
| S09           | B        | 12    | 60.4 (11.0)             | 53.8        | 71.4                            | 82.5                            | 67.1                           | 92.5                           |
| S10           | B        | 13    | 62.0 (13.1)             | 45.5        | 82.0                            | 83.4                            | 75.1                           | 94.3                           |
| S11           | B        | 16    | 63.8 (12.2)             | 45.9        | 91.4                            | 88.1                            | 77.0                           | 95.2                           |
| S12           | B        | 13    | 60.3 (11.5)             | 51.3        | 75.3                            | 85.6                            | 67.7                           | 94.9                           |
| S13           | B        | 10    | 56.5 (13.7)             | 46.1        | 74.8                            | 86.0                            | 84.8                           | 97.0                           |
| S14           | B        | 17    | 66.6 (11.4)             | 38.4        | 78.6                            | 91.5                            | 75.4                           | 92.6                           |
| S15           | C        | 15    | 59.9 (10.3)             | 40.3        | 77.3                            | 94.6                            | 71.2                           | 94.2                           |
| S16           | C        | 13    | 60.6 (14.2)             | 43.7        | 88.1                            | 88.8                            | 71.1                           | 98.3                           |
| S17           | C        | 12    | 61.5 (11.0)             | 50.2        | 94.0                            | 82.1                            | 63.6                           | 97.2                           |
| S18           | C        | 15    | 60.6 (11.0)             | 48.7        | 91.9                            | 92.6                            | 55.1                           | 96.2                           |
| S19           | C        | 11    | 56.8 (12.0)             | 52.9        | 94.9                            | 88.0                            | 69.3                           | 94.5                           |
| S20           | C        | 18    | 64.5 (10.2)             | 50.2        | 81.6                            | 96.0                            | 55.0                           | 96.6                           |
| S21           | C        | 16    | 61.6 (14.0)             | 43.5        | 70.3                            | 90.6                            | 69.9                           | 96.9                           |
| S22           | D        | 20    | 61.7 (13.7)             | 42.1        | 93.1                            | 94.2                            | 58.1                           | 98.1                           |
| S23           | D        | 17    | 64.6 (10.2)             | 53.0        | 78.3                            | 84.2                            | 80.4                           | 94.4                           |
| S24           | D        | 17    | 65.3 (9.9)              | 41.7        | 76.5                            | 87.5                            | 82.3                           | 92.7                           |
| S25           | D        | 13    | 65.5 (12.3)             | 45.0        | 93.3                            | 90.7                            | 60.5                           | 96.9                           |
| S26           | D        | 13    | 64.7 (14.3)             | 39.4        | 85.3                            | 94.4                            | 59.7                           | 92.4                           |
| S27           | D        | 15    | 63.1 (12.8)             | 50.2        | 84.6                            | 96.3                            | 80.6                           | 92.3                           |
| S28           | D        | 13    | 58.6 (11.8)             | 50.9        | 86.3                            | 83.8                            | 59.0                           | 92.4                           |
| S29           | E        | 10    | 66.5 (13.4)             | 40.3        | 70.9                            | 96.0                            | 77.9                           | 94.9                           |
| S30           | E        | 16    | 61.3 (11.8)             | 39.2        | 87.7                            | 90.4                            | 82.0                           | 94.9                           |
| S31           | E        | 11    | 57.2 (10.9)             | 50.0        | 83.6                            | 95.4                            | 62.0                           | 94.0                           |
| S32           | E        | 16    | 59.3 (14.1)             | 45.5        | 80.8                            | 92.1                            | 76.2                           | 95.8                           |
| S33           | E        | 13    | 70.5 (9.7)              | 47.6        | 82.8                            | 82.1                            | 80.3                           | 92.3                           |
| S34           | E        | 17    | 63.5 (13.7)             | 41.4        | 70.7                            | 92.3                            | 84.9                           | 95.9                           |
| S35           | E        | 19    | 67.2 (11.5)             | 49.0        | 75.1                            | 95.8                            | 77.2                           | 93.3                           |
| S36           | F        | 13    | 62.6 (10.0)             | 45.6        | 72.2                            | 89.0                            | 81.1                           | 93.7                           |
| S37           | F        | 16    | 61.4 (12.1)             | 47.3        | 83.1                            | 95.7                            | 59.0                           | 94.0                           |
| S38           | F        | 14    | 59.8 (10.5)             | 43.0        | 90.1                            | 90.1                            | 59.8                           | 98.1                           |
|               |          |       |                         |             |                                 |                                 | 72.7                           |                                |
| S39           | F        | 14    | 58.2 (11.9)             | 47.3        | 73.0                            | 96.3                            |                                | 97.7                           |
| S40 S41       | F F      | 14 13 | 62.3 (12.6) 65.3 (12.2) | 43.2 53.3   | 94.8 91.9                       | 90.9 89.4                       | 71.5 80.5                      | 92.9 93.3                      |
|               | F        | 17    | 63.6 (13.4)             | 50.0        | 86.7                            | 93.3                            | 73.8                           | 96.4                           |
| S42 All sites | A-F      | 603   | 62.4 (12.1)             | 46.6        | 83.2                            | 90.6                            | 70.4                           | 95.0                           |

Region codes A-F and site codes are invented. Sens, sensitivity; Spec, specificity; PPV, positive predictive value; NPV, negative predictive value. The last row pools all sites.

Figure 4. Confusion matrix of Model B against echocardiography in the validation cohort (n = 198); cells give the number of participants.

![](images/picture_007.png)

<!--<annotation kind="description">-->The image is a confusion matrix comparing the true class of participants based on echocardiography results with the predicted class using Model B. The matrix is structured as a 3x3 grid. The rows represent the true classes: Normal (≥ 50%), Mildly reduced (41-49%), and Reduced (≤ 40%). The columns represent the predicted classes: Normal (≥ 50%), Mildly reduced (41-49%), and Reduced (≤ 40%). Each cell contains the number of participants corresponding to the intersection of the true and predicted classes. Specifically, the diagonal cells (Normal predicted for Normal, Mildly reduced predicted for Mildly reduced, and Reduced predicted for Reduced) show the highest counts: 104, 27, and 29 participants respectively. Off-diagonal cells show mismatches: 12 participants with a true class of Normal but predicted as Mildly reduced, 9 with a true class of Mildly reduced but predicted as Normal,<!--<annotation/>-->

Participants (n)

### 3.4 Subgroups by age

Sensitivity and specificity of Model B declined with age in the derivation cohort (Fig. 5). Sensitivity fell from 88.2% in participants aged 18-44 years to 74.1% in those aged 80 years or older, while specificity fell from 91.5% to 81.2%. The oldest group was the smallest, and its estimates are the least precise.

Figure 5. Sensitivity and specificity of Model B by age group in the derivation cohort.

![](images/picture_008.png)

<!--<annotation kind="description">-->The bar chart illustrates the sensitivity and specificity percentages across different age groups. For the 18-44 age group, sensitivity is 88.2% and specificity is 91.5%. In the 45-64 age group, sensitivity drops to 84.6% while specificity is 89.0%. The 65-79 age group shows a further decrease in sensitivity to 80.3% and specificity to 85.7%. The oldest group, aged 80 and above, has the lowest sensitivity at 74.1% and a specificity of 81.2%. The chart uses blue bars to represent sensitivity and orange bars for specificity, with values clearly labeled above each bar.<!--<annotation/>-->

### 3.5 Performance across sites

The number of participants and the performance of Model B at each of the 42 sites are listed in Table 3. Site sizes ranged from 10 to 20 participants. Sensitivity and specificity varied between sites, as expected for small samples, without a clear pattern by region.

### 3.6 Follow-up

Participants were followed for twelve months. Mean LVEF remained stable in the group with low predicted risk, between 57.2% and 58.4%, and rose from 41.2% to 45.3% in the group with high predicted risk, most of whom started guideline-directed treatment after the baseline visit (Fig. 6).

Figure 6. Mean LVEF at follow-up by predicted risk group; error bars show one standard deviation.

![](images/picture_009.png)

<!--<annotation kind="description">-->The line chart displays two data series, one in blue and the other in orange, representing "Low predicted risk" and "High predicted risk" respectively. The x-axis is labeled "Months since baseline" and ranges from 0 to 12 months. The y-axis is labeled "LVEF (%)" and ranges from 30% to 70%. The blue line, representing low predicted risk, starts at approximately 58% at 0 months and shows a slight decline over time, ending at around 56% at 12 months. The orange line, representing high predicted risk, starts at about 42% at 0 months and shows a gradual increase, ending at approximately 46% at 12 months. Both lines have error bars indicating variability or confidence intervals at each time point. The chart suggests that individuals with low predicted risk have a higher left ventricular ejection fraction (LVEF) compared to those with high predicted risk, and this difference remains relatively stable<!--<annotation/>-->

### 3.7 Imaging substudy

The digital phantom was reconstructed without measurable distortion at every participating scanner (Fig. 7). The ellipse boundaries of the processed image matched the definition to within one pixel along both axes, and the mean intensities of the ten regions differed from their nominal values by less than 2%.

Figure 7. Digital head phantom (modified Shepp-Logan, computed from its ellipse definition) reconstructed as an MRI-like image; not a patient image.

![](images/picture_010.png)

<!--<annotation kind="description">-->The image is a cross-sectional view from a computed tomography (CT) scan of a human head. It shows the brain's anatomy, including the cerebral hemispheres, the lateral ventricles, and the surrounding skull. The letters "R" and "L" indicate the right and left sides of the patient, respectively. The bright white area in the center represents the cerebrospinal fluid-filled ventricles, while the darker areas are the brain tissue. The scan appears to be a standard axial slice, which is useful for diagnosing various conditions such as tumors, hemorrhages, or other abnormalities in the brain.<!--<annotation/>-->

## 4 Discussion

In this synthetic cohort, an ECG score that added five clinical variables discriminated reduced LVEF better than the ECG alone, with an AUC of 0.92 against 0.82. Errors in the three-class task were mostly between adjacent classes, which matters less in a screening pathway where a positive result leads to echocardiography rather than to treatment.

The decline in sensitivity with age is plausible: older adults more often have conduction disease, paced rhythms and atrial fibrillation, all of which change the ECG independently of ventricular function. A score meant for older populations may need to be calibrated, or validated, separately in that group.

Compared with the invented scores of earlier reports [3-5], both models here are simple: Model A reads eight leads rather than twelve, and Model B adds only five clinical variables that are recorded at almost every visit. Simplicity matters for adoption, because a score that needs variables from several systems is rarely run in practice, however well it discriminates in a study.

For a health system, the practical question is how many echocardiograms a score saves and how many cases it misses. At the threshold used here, Model B would send 39 of 198 validation participants (19.7%) to echocardiography and miss 7 of the 36 with reduced LVEF. Whether that balance is acceptable depends on local capacity, and it can be shifted by moving the threshold.

Site-level results varied, as they always will with small samples. Reporting them in full lets a reader see the spread rather than a single pooled figure, and it shows where a local check of performance would be worthwhile before adoption [7].

### 4.1 Limitations

Every participant, measurement and result in this document is invented. The document exists to test software that converts scientific articles; it must not be cited as evidence about electrocardiography, echocardiography or any clinical decision. Its tables and figures were drawn from known values so that the output of a conversion can be checked exactly [8].

## 5 Conclusions

Within the limits of a synthetic test document, adding routinely available clinical variables to an ECG score improved the detection of reduced LVEF, and its performance was consistent across invented sites and stable over follow-up.

## Abbreviations

AUC, area under the receiver operating characteristic curve; BMI, body mass index; CI, confidence interval; ECG, electrocardiogram; IQR, interquartile range; LVEF, left ventricular ejection fraction; NPV, negative predictive value; PPV, positive predictive value; SD, standard deviation.

## Author contributions

MT and IS designed the invented study. NF built the invented models. TD drew the synthetic figures. All four invented authors approved this synthetic text.

## Declarations

Synthetic test document. All names, affiliations, data, results and references in this article are invented, and the journal named in the masthead does not exist. The text, figures and tables are dedicated to the public domain (CC0-1.0). Funding: none. Competing interests: none. Ethics approval: not applicable; no human participant took part. Data availability: the values behind every figure and table are published with the generator of this document.

## References

[1] Testwell M, Fixture N. An invented survey of electrocardiograms in primary care. Synth J Card Test. 2024;1:11-19.

[2] Sampleton I. Placeholder methods for cheap screening tests. Fict Rev Signals. 2023;7:201-209.

[3] Dummond T, Testwell M. Imaginary features of the QRS complex. Synth J Card Test. 2025;2:45-52.

[4] Fixture N, Sampleton I, Dummond T. A made-up network for twelve-lead signals. Proc Invented Conf Cardiol. 2025:88-95.

[5] Mockridge P. Fabricated scores across fabricated sites. Fict Rev Signals. 2024;8:12-20.

[6] Mockridge P, Stubbington R. Twelve months of invented follow-up. Synth J Card Test. 2025;2:130-138.

[7] Stubbington R. Why site-level results matter in imaginary studies. Fict Rev Signals. 2025;9:77-81.

[8] Testwell M, Sampleton I. Ground truth by construction: drawing documents from known values. Synth J Card Test. 2026;3:1-6.