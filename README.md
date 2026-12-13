# Computer Vision Receipt Renaming Tool

Originally developed in mid 2025, moved to clean repo end 2026.

Takes in receipt images in .png, .jpg etc format in `/data/input` and uses an OpenAI vision model to rename receipts into `YYYYMMDD-vendor-price.ext` format and returns renamed receipt image files in `/data/output`.

## To use:

Create a .env file containing your OpenAI API key in the format 'OPENAI_API_KEY=your_key'

Place receipts to be renamed into `/data/input`, navigate to the working directory and execute

`docker build -t receipt-renamer .`

`docker run --env-file .env -v "$(pwd)/data:/data" receipt-renamer`
