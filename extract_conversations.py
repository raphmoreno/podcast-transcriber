import json
from datetime import datetime

def convert_timestamp(timestamp):
    # Convert Unix timestamp to readable format
    return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')

def extract_conversations():
    try:
        # Read the conversations.json file
        with open('conversations.json', 'r') as file:
            conversations = json.load(file)
        
        # Extract only title and create_time
        extracted_data = []
        for conv in conversations:
            extracted_data.append({
                'title': conv['title'],
                'create_time': convert_timestamp(conv['create_time'])
            })
        
        # Write the extracted data to a new file
        with open('extracted_conversations.json', 'w') as file:
            json.dump(extracted_data, file, indent=2)
        
        print("Successfully extracted conversations to extracted_conversations.json")
        
    except FileNotFoundError:
        print("Error: conversations.json file not found")
    except json.JSONDecodeError:
        print("Error: Invalid JSON format in conversations.json")
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    extract_conversations() 