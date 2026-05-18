# Memo-Assistant

An intelligent voice-to-structured-data automation engine designed to transform unstructured audio memos into organized, actionable digital workflows.

This tool automates the process of transcribing spoken audio notes and uses Large Language Models (LLMs) to automatically categorize, summarize, and extract key metrics into structured data formats. It is specifically tailored to eliminate manual data entry and bridge the gap between spontaneous voice recordings and database-ready logs.

> **Core Concepts**: Speech Recognition, Large Language Models (LLMs), Prompt Engineering, Data Parsing, Pipeline Automation, and Environment Management.

---


## Features

- **Automated Transcription**: Integrated speech-to-text pipeline captures and processes raw audio files with high accuracy.
- **LLM-Driven Extraction**: Leverages generative AI to analyze unstructured text, parsing out key insights and actionable metrics.
- **Dynamic Formatting**: Converts spontaneous, conversational audio into perfectly formatted **JSON**, **Markdown**, or custom database structures.
- **Intelligent Classification**: Automatically categorizes, summarizes, and structures notes according to user-defined contexts.
- **Isolated Environment**: Built with strict dependency management using Conda to ensure high reproducibility and clean cross-platform deployment.

---

## Architecture

### Data Processing Pipeline
The application uses a modular sequential pipeline to fluidly move data from an acoustic waveform into a structured database:

- **Audio Capture & Ingestion**:
  - Accepts unstructured voice memos in standard audio formats.
  - Pre-processes audio files to ensure compatibility with speech-to-text engines.

- **Transcription Engine (Speech-to-Text)**:
  - Processes the audio stream into a raw text transcript.
  - Cleans up basic formatting and prepares the raw text for LLM interpretation.

- **Structuring Engine (LLM Backend)**:
  - Passes the raw transcription through a specialized prompt context.
  - Isolates core metrics, task items, and categorizations, stripping away conversational filler.
  - Validates and outputs clean, parseable JSON or Markdown payloads.

### Environment & Control
1. **Isolated Dependency Flow**: Managed inside a dedicated Conda environment to strictly isolate AI frameworks and audio processing libraries.
2. **Modular AI Connectors**: Designed with an adaptable backend interface, allowing easy switching between different local or API-based language models.

---

📬 **Contact**  
If you have any questions:  
📧 [badillouribeguillermoca@gmail.com](mailto:badillouribeguillermoca@gmail.com)

📄 **License**  
This repository is licensed under the MIT License.
