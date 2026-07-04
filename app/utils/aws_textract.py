import boto3
import os

def extract_text_from_image_pdf(file_path):
	textract = boto3.client(
		'textract',
		aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
		aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
		region_name=os.getenv('AWS_REGION', 'us-east-1')
	)
	with open(file_path, 'rb') as document:
		imageBytes = document.read()
	response = textract.detect_document_text(Document={'Bytes': imageBytes})
	text = ''
	for item in response['Blocks']:
		if item['BlockType'] == 'LINE':
			text += item['Text'] + '\n'
	return text
