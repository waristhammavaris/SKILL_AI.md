---
name: binary-native
description: Convert supplied text or files to reversible native binary frames and verify exact restoration.
---
# Binary Native Sphere
Use only explicitly supplied content. The bundled ../../binary_native.py is a Python standard-library CLI. Run only if an authorized Python runtime and actual script bytes are available.
- encode SOURCE OUTPUT: preserve file bytes.
- text TEXT OUTPUT: encode Unicode as UTF-8.
- verify FRAME: validate length and SHA-256.
- decode FRAME OUTPUT: recover original bytes.
Never overwrite existing files. Report actual exit codes and distinguish byte integrity from authenticity. No network, automatic background execution, encryption, or machine-code generation. The GIF illustrates forward/reverse verification only.
Run `python -B -m unittest discover -s tests -v` from plugin root.
