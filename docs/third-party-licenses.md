# Third-party licensing inventory

Phase 1 inventory recorded from installed Python/Node package metadata and upstream model and engine sources on 2026-12-19. The distribution ships original project code, the model manifest and the existing HTML dashboard. It does not redistribute third-party wheels, runtime archives, voice weights, LLM weights or datasets.

| Component | License reported by upstream/package |
| --- | --- |
| FastAPI, Pydantic | MIT |
| Uvicorn, pypdf, psutil, zstandard | BSD-3-Clause |
| python-multipart | Apache-2.0 |
| pytest, Ruff, mypy, build | MIT |
| HTTPX | BSD-3-Clause |
| MCP Python SDK 1.30.0 | MIT |
| jsonschema 4.26.0 | MIT |
| keyring 25.x | MIT |
| Twine | Apache-2.0 |
| React, React DOM, Vite and React Vite plugin | MIT |
| lucide-react | ISC |

External runtime/model components:

- Ollama source is MIT licensed. Linux release archives are downloaded from the upstream publisher; their bundled libraries have separate licenses. [Ollama license](https://github.com/ollama/ollama/blob/main/LICENSE).
- Reviewed Qwen3 models in the catalog use the Apache 2.0 license, with manifest digests and download sizes recorded in the catalog. [Qwen3 license](https://ollama.com/library/qwen3:latest/blobs/d18a5cc71b84).
- Whisper.cpp is MIT licensed; the Whisper model code and weights have their own upstream MIT license. Use the version and license from the downloaded build. [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Whisper](https://github.com/openai/whisper).
- Piper is GPL-3.0-or-later. Balaji invokes the independently installed CLI as a subprocess. The required Python package and its models are distributed by their upstream projects. [Piper licensing](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md).
- The legacy Lessac voice has restricted training data. Existing local installations remain selectable. A new installation uses LJSpeech medium by default, with public-domain training recordings per Piper's upstream inventory. Voice cards and training-chain provenance need review before any redistribution. [Piper voice lineage](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md).
- FFmpeg's license depends on its build (LGPL/GPL), and OS audio utilities and drivers retain their distribution licenses. They are user-installed external executables. [FFmpeg legal information](https://ffmpeg.org/legal.html).
- The optional user-selected embedding model, training datasets, speech model versions and future integrations need individual review before distribution or automatic provisioning.

The clean Linux wheel environment also resolved the following transitive Python dependencies.

| License metadata | Packages and tested versions |
| --- | --- |
| MIT | annotated-doc 0.0.7, annotated-types 0.8.0, anyio 4.16.0, h11 0.16.0, pydantic-core 2.50.5, typing-inspection 0.4.5 |
| BSD-3-Clause | click 8.5.1, idna 3.22, starlette 1.11.1 |
| Apache-2.0 | opentelemetry-api 1.46.2 |
| PSF-2.0 | typing-extensions 4.16.0 |

The wheel's dependency check passed. All 67 npm packages installed for the Linux frontend build reported licenses in their package metadata (58 MIT, 6 ISC, 1 Apache-2.0, 1 CC-BY-4.0, 1 BSD-3-Clause). The 50 locked platform-specific optional packages absent from this Linux installation require review when validating those platforms. The Node dependency tree is fixed by the existing package-lock.json.

The following master implementation optional components were installed in the development environment on 2026-12-20. License entries reflect the installed distribution metadata.

| Optional component and version | License metadata |
| --- | --- |
| PySide6-Essentials and shiboken6 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| python-xlib 0.33 | LGPLv2+ |
| dbus-next 0.2.3 | MIT |
| NumPy 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| Playwright 1.66.1 | Apache-2.0 |
| python-docx 1.2.0 | MIT |
| openpyxl 3.1.5 | MIT |
| ReportLab 4.5.1 | BSD (as reported by package metadata) |
| Piper 1.9.2 | GPL-3.0-or-later |

OpenWakeWord was not installed on Python 3.12 because its Linux runtime dependency could not be resolved. Its upstream code is Apache-2.0, and pretrained model and training artifact licensing require separate review. [OpenWakeWord](https://github.com/dscripka/openWakeWord).

## Alpha distribution boundary

The alpha includes Apache-2.0 project source, packaging metadata, original frontend source in the sdist, the built React interface and the Qwen model catalog. The included React, React DOM, scheduler, lucide-react and Vite notices are in `balaji/web/chat/NOTICES.txt` inside the wheel. The separately installed [pywhispercpp 1.5.1](https://pypi.org/project/pywhispercpp/1.5.1/) binding reports MIT. Dependencies are references resolved by the installer. The wheel and source distribution exclude model files, datasets, generated audio, dependency wheels, bundled browser engines and third-party executable archives. Installing or redistributing those separately requires attention to their own terms.

| External component | Reviewed upstream terms |
|---|---|
| Qwen3 catalog, 0.6B through 32B | [Qwen3 open weights](https://github.com/QwenLM/Qwen3#license-agreement) use Apache-2.0. The checked-in manifest contains names and digests only. |
| Whisper tiny.en and whisper.cpp | [Whisper weights and code](https://github.com/openai/whisper#license) and the [whisper.cpp engine](https://github.com/ggml-org/whisper.cpp/blob/master/LICENSE) use MIT. |
| Piper and en_US-ljspeech-medium | [Piper](https://github.com/OHF-Voice/piper1-gpl) is GPL-3.0-or-later. The [voice repository and card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/medium/MODEL_CARD) display MIT at repository level and public domain for the dataset. [Upstream provenance](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) lists this training dataset as public domain. No independent license grant for redistributing the ONNX file is inferred from dataset status. |
| Wake detection | [openWakeWord](https://github.com/dscripka/openWakeWord#license) code uses Apache-2.0. Its included pretrained models use CC BY-NC-SA 4.0. No pretrained models are included in this release. Wake activation defaults to off. |
| Presentation support | [python-pptx](https://github.com/scanny/python-pptx) 1.0.2 reports MIT and [XlsxWriter](https://github.com/jmcnamara/XlsxWriter) 3.3.7 reports BSD-2-Clause. |

No voice, embedding or wake model supplied separately by a user has been reviewed for redistribution. The alpha makes no license claim over those assets. Historical development inventories above describe the versions inspected at the time.
