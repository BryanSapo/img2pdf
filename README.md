# img2pdf

A desktop application that converts image files into a single PDF. Built with PyQt6 and Pillow.

## Features

- **Upload images** via file picker or drag & drop
- **Reorder pages** by dragging items in the list
- **Convert** all images into one PDF (held in memory)
- **Download** the PDF only when you click the download button
- Supports PNG, JPG, JPEG, BMP, GIF, TIFF, and WebP
- Dark UI with a Catppuccin-inspired color scheme

## Requirements

- Python 3.12+
- [uv](https://github.com/astral-sh/uv)

## Getting Started

```bash
# Install dependencies
uv sync

# Run the app
uv run python main.py
```

## Usage

1. Click **Upload Images** or drag & drop files onto the list.
2. Reorder images by dragging them within the list.
3. Click **Convert to PDF** to generate the PDF in memory.
4. Click **Download PDF** to save the file to disk.
5. Use **Clear All** to reset and start over.
