import base64
import os
from typing import Dict, List

import fitz
from docx import Document
from bytez import Bytez

from Snapleaner_Ai_powered_Image_query_IRS import settings

MODEL_NAME = "google/gemini-2.5-flash"

BYTEZ_API_KEY = settings.key
bytez_client = Bytez(api_key=BYTEZ_API_KEY)
model = bytez_client.model(MODEL_NAME)


def encode_image_to_base64(image_path: str) -> str:
    with open(image_path, "rb") as image_file:
        encoded = base64.b64encode(image_file.read()).decode("utf-8")
    return encoded


def get_mime_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt": "text/plain",
    }
    return mime_types.get(ext, "application/octet-stream")


def is_image_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext in [".jpg", ".jpeg", ".png"]


def is_pdf_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext == ".pdf"


def is_docx_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext == ".docx"


def is_txt_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext == ".txt"


def call_ai(messages: List[Dict]) -> str:
    response = list(model.run(messages))
    raw = str(response[0].get("content", "")).strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return raw


def process_image_file(file_path: str, question: str) -> str:
    base64_image = encode_image_to_base64(file_path)
    mime_type = get_mime_type(file_path)

    prompt = f"""You are an AI assistant analyzing an image. Please answer the following question based on the image content:

Question: {question}

Provide a detailed and accurate response based on what you see in the image."""

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image", "base64": f"data:{mime_type};base64,{base64_image}"},
            ],
        }
    ]

    return call_ai(messages)


def extract_text_from_pdf(file_path: str) -> str:
    text_content = []
    doc = fitz.open(file_path)

    for page_num in range(len(doc)):
        page = doc[page_num]
        text_content.append(page.get_text())

    doc.close()
    return "\n\n".join(text_content)


def process_pdf_file(file_path: str, question: str) -> str:
    extracted_text = extract_text_from_pdf(file_path)

    if not extracted_text.strip():
        return "The PDF appears to be empty or contains no extractable text."

    prompt = f"""You are an AI assistant analyzing a PDF document. The document contains the following text:

{extracted_text}

Based on the above content, please answer the following question:

Question: {question}

Provide a detailed response based on the document content."""

    messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]

    return call_ai(messages)


def extract_text_from_docx(file_path: str) -> str:
    doc = Document(file_path)
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    return "\n\n".join(paragraphs)


def process_docx_file(file_path: str, question: str) -> str:
    extracted_text = extract_text_from_docx(file_path)

    if not extracted_text.strip():
        return "The DOCX document appears to be empty."

    prompt = f"""You are an AI assistant analyzing a Word document. The document contains the following text:

{extracted_text}

Based on the above content, please answer the following question:

Question: {question}

Provide a detailed response based on the document content."""

    messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]

    return call_ai(messages)


def process_txt_file(file_path: str, question: str) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        extracted_text = f.read()

    if not extracted_text.strip():
        return "The text file appears to be empty."

    prompt = f"""You are an AI assistant analyzing a text file. The file contains the following content:

{extracted_text}

Based on the above content, please answer the following question:

Question: {question}

Provide a detailed response based on the file content."""

    messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]

    return call_ai(messages)


def process_file(file_path: str, question: str) -> str:
    filename = os.path.basename(file_path)

    if is_image_file(filename):
        return process_image_file(file_path, question)
    elif is_pdf_file(filename):
        return process_pdf_file(file_path, question)
    elif is_docx_file(filename):
        return process_docx_file(file_path, question)
    elif is_txt_file(filename):
        return process_txt_file(file_path, question)
    else:
        return f"Unsupported file type: {filename}"


def clean_response(response: str) -> str:
    response = response.strip()
    if response.startswith("```json"):
        response = response[7:]
    elif response.startswith("```"):
        response = response[3:]

    if response.endswith("```"):
        response = response[:-3]

    response = response.strip()
    return response


def process_multiple_files(files: List[str], question: str) -> List[Dict[str, str]]:
    results = []

    for file_path in files:
        filename = os.path.basename(file_path)
        try:
            response = process_file(file_path, question)
            cleaned_response = clean_response(response)
            results.append(
                {
                    "filename": filename,
                    "response": cleaned_response,
                    "status": "success",
                }
            )
        except Exception as e:
            results.append(
                {
                    "filename": filename,
                    "response": f"Error processing file: {str(e)}",
                    "status": "error",
                }
            )

    return results


def merge_responses(results: List[Dict[str, str]], question: str) -> str:
    successful_responses = [r for r in results if r["status"] == "success"]

    if not successful_responses:
        return "No files were processed successfully. Please check the uploaded files and try again."

    if len(successful_responses) == 1:
        return successful_responses[0]["response"]

    combined_content = ""
    for idx, result in enumerate(successful_responses, 1):
        combined_content += (
            f"\n--- File {idx}: {result['filename']} ---\n{result['response']}\n"
        )

    prompt = f"""You have analyzed multiple files and received the following responses:

{combined_content}

Original Question: {question}

Please provide a consolidated, comprehensive answer that addresses the question based on all the file contents. Merge relevant information and provide a cohesive response."""

    messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]

    return clean_response(call_ai(messages))


def chat_without_files(question: str, chat_history: List[Dict[str, str]]) -> str:
    messages = []

    for msg in chat_history:
        messages.append(
            {"role": msg["role"], "content": [{"type": "text", "text": msg["content"]}]}
        )

    messages.append({"role": "user", "content": [{"type": "text", "text": question}]})

    return call_ai(messages)
