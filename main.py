#from openai import OpenAI

from PIL import Image, ImageEnhance, ImageFilter
from dotenv import load_dotenv
from pydantic import BaseModel
from datetime import date
from prompt import IMAGE_PROMPT

import openai
import base64
import shutil
import os

#Define directories
receipts_directory = os.environ.get("INPUT_DIR", "/data/input")
output_directory = os.environ.get("OUTPUT_DIR", "/data/output")

#Load env variables and openAI api key
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

#Set up openAI Client
client = openai.OpenAI(api_key=api_key)

#Define response format class
class ReceiptInfo(BaseModel):
    date: date
    vendor: str
    price: float
    confidence: str

def is_valid_image(file):
    if not file.is_file():
        return False

    # Skip non-image files
    if not file.name.lower().endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp')):
        print(f"Skipping non-image file: {file.name}")
        return False

    try:
        with Image.open(file.path) as img:
            img.verify()  # Check if image is complete
        return True
    except Exception:
        print(f"Skipping corrupted/truncated image: {file.name}")
        return False

def get_response(message):
    try:
        response = client.responses.parse(
            model="gpt-5-mini-2025-08-07",
            input=message,
            text_format=ReceiptInfo
        )

        finalresponse = response.output_parsed
        print(finalresponse)

    except openai.APIError as e:
        print(f"OpenAI API error: {e}")
        return None
    except openai.RateLimitError as e:
        print(f"Rate limit exceeded: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

    return finalresponse

# Function to encode the image
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")

#Create API Message
def create_message(file_path):
    base64_image = encode_image(file_path)
    message = [
        {"role": "system", "content": IMAGE_PROMPT},
        {"role": "user", "content": [
            {"type": "input_image", "image_url": f"data:image/jpeg;base64,{base64_image}", "detail": "high"}
        ]
         }
    ]

    return message

def get_new_receipt_name_path(response, file):
    # Create new name for receipt
    date_str = response.date.strftime("%Y%m%d")
    ext = os.path.splitext(file.name)[1].lower()
    base_name = f"{date_str}-{response.vendor}-{response.price}"

    # Find a name that doesn't already exist (adds -2, -3, ... for extra pages)
    new_receipt_name = f"{base_name}{ext}"
    destination_path = os.path.join(output_directory, new_receipt_name)

    counter = 2
    while os.path.exists(destination_path):
        new_receipt_name = f"{base_name}-{counter}{ext}"
        destination_path = os.path.join(output_directory, new_receipt_name)
        counter += 1

    return new_receipt_name, destination_path



def main(boolprocessall=True):
    os.makedirs("data/output", exist_ok=True)

    with os.scandir(receipts_directory) as files:
        for file in files:
            # Check if image is valid BEFORE processing
            if not is_valid_image(file):
                continue

            print(f"Processing file: {file.name}")
            message = create_message(file.path)
            response = get_response(message)

            if response is None:
                print(f"OpenAI API Error, skipping file: {file.name}")
                continue


            new_receipt_name, destination_path = get_new_receipt_name_path(response, file)


            try:
                shutil.copy(file.path, destination_path)
                print(f"File '{file.name}' copied to '{output_directory}' and renamed to '{new_receipt_name}'.")
            except FileNotFoundError:
                print(f"Error: Source file '{file.name}' not found.")
            except PermissionError:
                print(f"Error: Permission denied when copying to '{output_directory}'.")
            except Exception as e:
                print(f"An unexpected error occurred: {e}")

            #os.remove(file.path)

            if not boolprocessall:
                exit()

main(True)



