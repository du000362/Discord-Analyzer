import pandas as pd
import re
from bs4 import BeautifulSoup
import os
import sys

# Simple logging function
def log(message):
    print(message)
    sys.stdout.flush()

def parse_html_to_dataframe(html_file):
    """
    Parse HTML Discord chat export to a pandas DataFrame
    
    Parameters:
    html_file (str): Path to the HTML file
    
    Returns:
    DataFrame: DataFrame with columns: timestamp, author, content
    """
    log(f"Parsing HTML Discord chat file: {html_file}")
    
    # Initialize empty lists
    timestamps = []
    authors = []
    contents = []
    
    try:
        with open(html_file, 'r', encoding='utf-8', errors='ignore') as f:
            log("Reading HTML file...")
            html_content = f.read()
            log(f"File read successfully: {len(html_content)} bytes")
        
        log("Creating BeautifulSoup object...")
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Approach 1: Standard Discord chat export format
        log("Trying standard Discord format...")
        chat_messages = soup.find_all('div', class_='chatlog__message-group')
        
        if chat_messages:
            log(f"✓ Found {len(chat_messages)} messages using standard Discord format")
            
            for i, message in enumerate(chat_messages):
                # Get author
                author_element = message.find('span', class_='chatlog__author')
                author = author_element.text.strip() if author_element else "Unknown"
                
                # Get timestamp
                timestamp_element = message.find('span', class_='chatlog__timestamp')
                timestamp = timestamp_element.text.strip() if timestamp_element else "Unknown"
                
                # Get content
                content_elements = message.find_all('div', class_='chatlog__content')
                content = ' '.join([elem.text.strip() for elem in content_elements]) if content_elements else ""
                
                # Log progress periodically
                if i % 100 == 0 and i > 0:
                    log(f"Processed {i} messages...")
                
                # Append to lists
                timestamps.append(timestamp)
                authors.append(author)
                contents.append(content)
            
            log(f"Processing completed - extracted {len(timestamps)} messages")
        else:
            # Approach 2: Alternative Discord format (newer version)
            log("Standard format not found. Trying alternative Discord format...")
            chat_messages = soup.find_all('div', class_='message-group')
            
            if chat_messages:
                log(f"✓ Found {len(chat_messages)} messages using alternative Discord format")
                
                for i, message in enumerate(chat_messages):
                    # Get author
                    author_element = message.find('h2')
                    author = author_element.text.strip() if author_element else "Unknown"
                    
                    # Get timestamp
                    timestamp_element = message.find('span', class_='timestamp')
                    timestamp = timestamp_element.text.strip() if timestamp_element else "Unknown"
                    
                    # Get content
                    content_elements = message.find_all('div', class_='message')
                    content = ' '.join([elem.text.strip() for elem in content_elements]) if content_elements else ""
                    
                    # Append to lists
                    timestamps.append(timestamp)
                    authors.append(author)
                    contents.append(content)
                
                log(f"Processing completed - extracted {len(timestamps)} messages")
            else:
                # Approach 3: Generic detection based on structure
                log("Standard formats not found, attempting generic message detection...")
                
                # Look for generic message elements
                potential_message_containers = soup.find_all(['div', 'li'], class_=lambda c: c and any(term in str(c).lower() for term in ['message', 'chat', 'msg']))
                
                if potential_message_containers:
                    log(f"Found {len(potential_message_containers)} potential message containers")
                    
                    for container in potential_message_containers:
                        # Try to extract data using common patterns
                        author_element = container.find(['span', 'div', 'h2', 'h3'], class_=lambda c: c and any(term in str(c).lower() for term in ['author', 'username', 'user', 'nick']))
                        author = author_element.text.strip() if author_element else "Unknown"
                        
                        timestamp_element = container.find(['span', 'div', 'time'], class_=lambda c: c and any(term in str(c).lower() for term in ['time', 'date', 'timestamp']))
                        timestamp = timestamp_element.text.strip() if timestamp_element else "Unknown"
                        
                        content_element = container.find(['div', 'span', 'p'], class_=lambda c: c and any(term in str(c).lower() for term in ['content', 'text', 'body']))
                        content = content_element.text.strip() if content_element else ""
                        
                        # Only add if we found something resembling content
                        if content:
                            timestamps.append(timestamp)
                            authors.append(author)
                            contents.append(content)
                    
                    log(f"Processing completed - extracted {len(timestamps)} messages")
                else:
                    log("No message containers found, trying regex pattern matching...")
                    
                    # Try regex pattern matching
                    message_pattern = re.compile(r'([\w\s]+)\s+(\d{2}[-/]\w{3}[-/]\d{2}\s+\d{2}:\d{2}(?:\s*(?:AM|PM))?)\s+(.+?)(?=\n\n|\Z)', re.DOTALL)
                    matches = message_pattern.findall(html_content)
                    
                    if matches:
                        log(f"Found {len(matches)} message patterns using regex")
                        
                        for author, timestamp, content in matches:
                            timestamps.append(timestamp.strip())
                            authors.append(author.strip())
                            contents.append(content.strip())
        
        # Check if we found any messages
        if timestamps:
            log(f"Successfully extracted {len(timestamps)} messages from HTML")
            
            # Display a sample of the extracted data
            log("Sample of extracted data:")
            for i in range(min(3, len(timestamps))):
                log(f"Message {i+1}: {authors[i]} at {timestamps[i]} said: {contents[i][:100]}...")
            
            # Create DataFrame
            df = pd.DataFrame({
                'timestamp': timestamps,
                'author': authors,
                'content': contents
            })
            
            return df
        else:
            log("No messages found in the HTML file!")
            return pd.DataFrame(columns=['timestamp', 'author', 'content'])
            
    except Exception as e:
        log(f"Error parsing HTML file: {e}")
        return pd.DataFrame(columns=['timestamp', 'author', 'content'])

def main(html_file):
    """
    Main function to parse Discord HTML chat data
    
    Parameters:
    html_file (str): Path to the HTML file containing Discord chat data
    """
    # Get the base filename without extension
    base_filename = os.path.splitext(os.path.basename(html_file))[0]
    output_csv = f"{base_filename}_extracted.csv"
    
    print(f"------------------------------------------------------------")
    print(f"Starting Discord HTML parser for: {html_file}")
    print(f"Output will be saved as: {output_csv}")
    print(f"------------------------------------------------------------")
    
    # Parse the HTML file
    df = parse_html_to_dataframe(html_file)
    
    if len(df) == 0:
        print("\n❌ No messages were extracted. Please check the HTML file format.")
        return
    
    # Save to CSV
    df.to_csv(output_csv, index=False)
    print(f"\n✅ Successfully extracted {len(df)} messages from HTML")
    print(f"Data saved to {output_csv}")
    
    # Print basic stats
    print("\n------------------------------------------------------------")
    print("BASIC STATS")
    print("------------------------------------------------------------")
    print(f"Total messages: {len(df)}")
    print(f"Unique users: {df['author'].nunique()}")
    
    # Count messages per user
    user_counts = df['author'].value_counts()
    print("\nTop 5 most active users:")
    for user, count in user_counts.head(5).items():
        print(f"- {user}: {count} messages")
    
    print("\n------------------------------------------------------------")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python discord_html_parser.py <path_to_html_file>")
        sys.exit(1)
    
    html_file = sys.argv[1]
    main(html_file)