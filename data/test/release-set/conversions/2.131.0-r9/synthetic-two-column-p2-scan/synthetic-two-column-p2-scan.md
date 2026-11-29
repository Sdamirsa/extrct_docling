band-pass filter before feature extraction, and recordings with lead reversal or more than two seconds of artefact were flagged for manual review.

Figure 2. Synthetic 12-lead ECG in sinus rhythm at 75 beats per minute, with a lead Il rhythm strip (25 mm/s, 10 mm/mV). The waveform was generated, not recorded.

![](images/picture_001.png)

<!--<annotation kind="description">-->The image displays a 12-lead electrocardiogram (ECG or EKG) reading. It shows the electrical activity of the heart from multiple perspectives, which is essential for diagnosing various cardiac conditions. The leads are labeled as follows: aVR, V1, V2, V3, V4, V5, V6, aVL, V3, V4, V5, and V6. The ECG traces indicate the heart's rhythm and electrical conduction system, with the P waves, QRS complexes, and T waves visible. The bottom of the ECG sheet includes parameters such as the paper speed (25 mm/s), the scale (10 mm = 40 ms), and the amplitude (0.1 mm = 1 mV). This type of tracing is used to assess heart rate, rhythm, and detect abnormalities like arrhythmias, ischemia, or infarction.<!--<annotation/>-->

### 2.3 Echocardiography

Ly  b  mn   n d ne sonographers blinded to the ECG. Participants were classed as having normal LVEF (≥ 50%), mildly reduced LVEF (41–49%) or reduced LVEF (≤ 40%). The binary outcome of the main analysis was reduced LVEF; the three-class label was used for the agreement analysis.

### 2.4 Model development

Model A was an invented convolutional network that takes the eight independent leads of the ECG as input and returns the probability of reduced LVEF. Model B combined the output of Model A with age, sex, body mass index, hypertension and diabetes mellitus in a logistic regression. Both models were fitted in the derivation cohort only; thresholds were fixed before the validation cohort was examined, at the point that maximised Youden's index in derivation.

### 2.5 Imaging substudy

A subset of sites recorded cardiac magnetic resonance imaging. To check the image-processing pipeline independently of patient data, every scanner first reconstructed a digital head phantom computed from ten ellipses (Fig. 7). The phantom has a known geometry, so any distortion in the processed image can be attributed to the pipeline rather than to the subject.

### 2.6 Statistical analysis

Continuous variables are reported as mean (standard deviation) or median (interquartile range), and categorical variables as counts and percentages. Discrimination was summarised by the AUC with 95% confidence intervals from 2,000 bootstrap samples. Sensitivity, specificity and predictive values were computed at the prespecified thresholds. Three-class agreement was the proportion of participants on the diagonal of the confusion matrix. Repeated LVEF measurements were described by visit and predicted risk group without formal modelling. All analyses are invented; no statistical software was run on patient data.

## 3 Results

### 3.1 Participants

Of 1,024 adults assessed for eligibility, 414 were excluded: 187 had no stored digital ECG, 151 had no echocardiogram within 30 days and 76 declined consent. The derivation and validation cohorts were similar in age, sex and comorbidity, as Table 1 shows. Reduced LVEF was present in 74participants (18.3%) in derivation and 36 (18.2%) in validation.

Table 1. Baseline characteristics of the derivation and validation cohorts (synthetic data).

| Characteristic                 | Derivation (n = 405)   | Validation (n = 198)   |
|--------------------------------|------------------------|------------------------|
| Age, years, mean (SD)          | 63.4 (12.1)            | 62.8 (12.6)            |
| Female sex                     | 182 (44.9)             | 91 (46.0)              |
| BMI, kg/m2, mean (SD)          | 27.6 (4.8)             | 27.9 (5.1)             |
| Hypertension                   | 221 (54.6)             | 104 (52.5)             |
| Diabetes mellitus              | 97 (24.0)              | 45 (22.7)              |
| Atrial fibrillation            | 58 (14.3)              | 27 (13.6)              |
| LVEF, %, mean (SD)             | 52.1 (11.8)            | 51.7 (12.2)            |
| LVEF ≤ 40%                     | 74 (18.3)              | 36 (18.2)              |
| QRS duration, ms, median (IQR) | 98 (88–112)            | 97 (87–110)            |

Values are n (%) unless stated otherwise. SD, standard deviation; IQR, interquartile range; BMI, body mass index; LVEF, left ventricular ejection fraction.

### 3.2 Discrimination

In the validation cohort, Model B discriminated reduced from preserved or mildly reduced LVEF better than Model A (Fig. 3). The AUC was 0.92 for Model B and 0.82 for Model A; the clinical variables alone reached 0.71. At the prespecified threshold, Model B had a sensitivity of 80.6% and a specificity of 93.8%, against 72.2% and 90.1% for Model A (Table 2).

Figure 3. Receiver operating characteristic curves of Model A and Model B for reduced LVEF (≤ 40%) in the validation cohort (n = 198).

![](images/picture_002.png)

<!--<annotation kind="description">-->The image is a Receiver Operating Characteristic (ROC) curve graph comparing the performance of two models. The x-axis represents "1 - specificity" and ranges from 0.0 to 1.0, while the y-axis represents "Sensitivity" and also ranges from 0.0 to 1.0. There are three curves plotted: a solid line for "Model B (ECG + clinical)" with an Area Under the Curve (AUC) of 0.92, a dashed line for "Model A (ECG only)" with an AUC of 0.82, and a dotted line representing "Chance" with an AUC of 0.50. The solid line for Model B is the highest, indicating the best performance, followed by the dashed line for Model A, and the dotted line for chance, which serves as a baseline. The legend explaining the curves and their respective AUC values is located in the lower right part of the graph<!--<annotation/>-->

Table 2. Diagnostic performance for reduced LVEF (≤ 40%) in the validation cohort (n = 198).

| Model                    | AUC (95% CI)     |   Sens, % |   Spec, % |   F1 |
|--------------------------|------------------|-----------|-----------|------|
| Model A (ECG only)       | 0.82 (0.76–0.87) |      72.2 |      90.1 | 0.67 |
| Model B (ECG + clinical) | 0.92 (0.87–0.95) |      80.6 |      93.8 | 0.77 |
| Clinical score only      | 0.71 (0.63–0.79) |      61.1 |      84.0 | 0.52 |

AUC, area under the receiver operating characteristic curve; Cl, confidence interval; Sens, sensitivity; Spec, specificity. The clinical score used age, sex, BMI, hypertension and diabetes mellitus.

### 3.3 Three-class agreement

The three-class confusion matrix of Model B against echocardiography is shown in Fig. 4. Of 198 participants, 160 (80.8%) were placed in the correct class. Most errors were between adjacent classes: 12 participants with normal LVEF were labelled mildly reduced, and 9 with mildly reduced LVEF were labelled normal. Only 2 participants with reduced LVEF were labelled normal.