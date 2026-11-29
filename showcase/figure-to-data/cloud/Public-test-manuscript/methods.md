<!-- Written by extrct_docling 2.131.0-r9 from the run.json and check.json of the bundle "Public-test-manuscript". Every number and version is this PDF's own; check them against those files before use. -->

## PDF conversion

Public-test-manuscript.pdf (67 pages) was converted with extrct_docling 2.131.0-r9 (commit fdcb8bd135), a fork of Docling 2.131.0 (Docling Technical Report, arXiv:2408.09869) that adds pre- and post-processing steps. Pages were parsed with docling-parse 7.28.0. Page layout was detected with docling-project/docling-layout-heron. Tables were structured with TableFormer where the PDF's text layer held their text and with Granite-Vision 4.1-4B (ibm-granite/granite-vision-4.1-4b) otherwise, each the other's fallback (16 tables: TableFormer 15, Granite-Vision 1). Pictures were classified with docling-project/DocumentFigureClassifier-v2.5 and typed zero-shot with BiomedCLIP (microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224). Pictures with a non-content label (e.g. logo, signature, watermark) or repeated on 3 or more pages were marked as noise and left out of the markdown (0 of 15), unless typed as a medical image with confidence ≥ 0.9. Pictures covering at least 3% of the page were described by ibm-granite/granite-vision-4.1-4b (15 of 15); these descriptions are model output. Headings, captions and running headers and footers were then assigned by rule (structure rules version 1). The text was split into chunks of at most 512 tokens (sentence-transformers/all-MiniLM-L6-v2 tokenizer). The output holds 99.8% of the 16,953 words of the PDF's text layer (lowest page: 94.8%, page 29). In a separate step, anthropic/claude-sonnet-5.5 (cloud) read the plotted values of 11 of 12 chart figures (530 values); 10 reached the confidence threshold for the markdown.

## Software

- extrct_docling 2.131.0-r9 · release extrct_docling-v2.131.0-r9 · commit fdcb8bd135
- docling-slim 2.131.0
- docling-core 2.99.0
- docling-ibm-models 4.0.2
- docling-parse 7.28.0
- onnxruntime 1.29.0
- open-clip-torch 3.3.0
- pypdfium2 5.13.0
- torch 2.14.0 (CUDA 13.0)
- transformers 5.17.0
- Python 3.13.13
