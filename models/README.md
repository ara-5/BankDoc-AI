# OCR models

RapidOCR's default text recogniser is a Chinese and English model that leaves out
most spaces between English words ("NORTHWINDTEXTILESLTD", "30NoV2026"). BankDoc AI
uses PaddleOCR's English recogniser instead, which keeps them. Text detection and
the angle classifier are still RapidOCR's own models.

| File | Source | SHA-256 |
|---|---|---|
| `en_PP-OCRv3_rec_infer.onnx` | https://huggingface.co/SWHL/RapidOCR/blob/main/PP-OCRv3/en_PP-OCRv3_rec_infer.onnx | `ef7abd8bd3629ae57ea2c28b425c1bd258a871b93fd2fe7c433946ade9b5d9ea` |
| `en_dict.txt` | https://github.com/PaddlePaddle/PaddleOCR/blob/release/2.7/ppocr/utils/en_dict.txt | `5662df9d2d03f0e8ca0d3b0649d6acbab904b6a14b3d3521463c71c37c668ce3` |

Both are from PaddleOCR (https://github.com/PaddlePaddle/PaddleOCR) and are licensed
under the Apache License 2.0. The ONNX conversion is by the RapidOCR project, also
Apache 2.0.

To go back to RapidOCR's default recogniser, set `INTAKE_OCR_ENGLISH_MODEL=false`.
