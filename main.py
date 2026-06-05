import requests

from dotenv import load_dotenv
import json
import math 
import google.generativeai as genai

import os
import time 
import sys

import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

load_dotenv()



def destination_point(lat, lon, bearing, distance, R=6371000):
    φ1 = math.radians(lat)
    λ1 = math.radians(lon)
    θ = math.radians(bearing)
    δ = distance / R  # angular distance

    φ2 = math.asin(math.sin(φ1) * math.cos(δ) +
                   math.cos(φ1) * math.sin(δ) * math.cos(θ))

    λ2 = λ1 + math.atan2(math.sin(θ) * math.sin(δ) * math.cos(φ1),
                         math.cos(δ) - math.sin(φ1) * math.sin(φ2))

    return math.degrees(φ2), (math.degrees(λ2) + 540) % 360 - 180  # normalize lon


def generate_grid(tab_length, center_lat, center_lon, radius_meters):

    if tab_length % 2 == 0:
        raise ValueError("tab_length must be an odd number")

    grid = []
    half = tab_length // 2

    # spacing so that edge cells are exactly radius_meters away
    spacing = radius_meters / half if half > 0 else 0

    for i in range(-half, half + 1):       # row offset (north-south)
        row = []
        for j in range(-half, half + 1):   # col offset (east-west)
            # Step north/south first
            lat_temp, lon_temp = destination_point(center_lat, center_lon, 0, i * spacing)
            # Then step east/west
            lat_final, lon_final = destination_point(lat_temp, lon_temp, 90, j * spacing)
            row.append((lat_final, lon_final))
        grid.append(row)

    return grid


def location_parser(place,distance,grid_size,query,test) : 
    
    spaced_distance = distance / (grid_size//2)

    locations = generate_grid(grid_size,place[0],place[1],10000)

    final_data=[]
    next_page_token = ""
    count =0

    for tab in locations :
        for location in tab : 
            while True :

                url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?query={query}&location={location[0]},{location[1]}&radius={spaced_distance}&key={os.getenv('GOOGLE_MAPS_API_KEY')}" if next_page_token=="" else  f"https://maps.googleapis.com/maps/api/place/nearbysearch/json?pagetoken={next_page_token}&key={os.getenv('GOOGLE_MAPS_API_KEY')}"
                response = requests.get(url)
                data = response.json()

                tab =[]
                for place in data['results']:
                    url = f"https://maps.googleapis.com/maps/api/place/details/json?place_id={place['place_id']}&fields=name,website&key={os.getenv('GOOGLE_MAPS_API_KEY')}"
                    response = requests.get(url)
                    data_name_website = response.json()
                    tab.append(data_name_website['result'])

                final_data.append(tab)    

                if (test):
                    print(f"✅ {len(tab)} test companies were found successfully!")
                    return tab

                if not data.get('next_page_token') :
                    next_page_token = ""
                    break

                next_page_token=data['next_page_token']

    cleaned_data = []

    for tab in final_data :
        for obj in tab : 
            if not obj in cleaned_data:
                cleaned_data.append(obj)

    print(f"✅ {len(cleaned_data)} companies were found successfully!")

    return cleaned_data




def mail_finder(data):

    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel('gemini-2.0-flash-exp')
    
    res=[]
    batch_len=10
    for i in range (len(data)//batch_len):
        prompt  = """
            
            Take informations from this data and complete it by searching for the mail and important information of company/agency then make a json file containing a list of objects of this structure : 
            {
                "name": "name found in data",
                "website": "website found in data" or null,
                "mail" : "mail you have to search" or null,
                "information" : "information about the company"
            }
            
            REQUIREMENTS:
            - important information has to be written in french  
            - information corresponds to general information of thecompany/agency such as fields of activity, main expertise etc and unique information specifically about that company 
            - information specific to the website needs to be detailed

            MAIL REQUIRTEMENTS: 
            - find any type of mail you can get 
            - the mails you find has to be valid
            - you can generally find mails in legal notices 

            JSON REQUIREMENTS:
            - Use double quotes for strings
            - Use null for missing values
            - Ensure all brackets are closed
            - No trailing commas
            - Keep responses concise and valid

            """+f"""
            This is the current data : 
            {json.dumps(data[i*batch_len:(i+1)*batch_len],indent = 4)}
            """
        
        response = model.generate_content(prompt,generation_config={"response_mime_type": "application/json",})

        res.append(json.loads(response.text))
        

    data_result = []
    for tab in res :
        for obj in tab:
            data_result.append(obj)

    print(f"✅ Emails and informations were parsed successfully!")

    return data_result

def mail_core(agency,data,model):
    
    
    prompt  = f"""
        Take information from this data and write an authentic spontanius application. 
        
        Requirements : 
        - The format of the application has to be in HTML. 
        - After finishing the mail content and polite formula dont add information about the sender because the sender already has an email signature
        - Analyse and read thoroughly the data file to personalize the email  
        - You will only need to send the core of the mail with the html tag <p></p>
        - Don't detail information about skills or projects. Don't mention specifics such as langages or frameworks or technicalities. This needs to be light for the purpose of the application. 
        - Don't forget that this mail is supposed to be sent by a human, so try to be as authentic and as close as possible to the sender. 
        - Remember to mention that a CV will be attached 

        This is the company data : 
        {agency}

        And this is the sender data : 
        {data[1]}
        
        Don't forget that the data that was given is only a reference. You will need to write a good application that makes sense for the sender.
        """

    response = model.generate_content(prompt,generation_config={"response_mime_type": "text/plain",})
    response_text = response.text
    response_text = response_text[7:len(response_text)-4]

    res = f'<div dir="ltr">{response_text}{data[0]["signature"]}</div>'
    return res
    

def mail_sender(data, json_files):
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel('gemini-2.0-flash-exp')

    attachments=[]
    for root, dirs, files in os.walk(f"data/{sys.argv[1]}/attached_files"):
            for file in files:
                with open(f"data/{sys.argv[1]}/attached_files/{file}", "rb") as f:
                    attachments.append((file,f.read()))
    for agency in data :
        if (agency["mail"]):
            sender_email = json_files[0]["mail"]
            
            receiver_email = agency["mail"]

            msg = MIMEMultipart()
            msg["From"] =sender_email
            msg["To"] = sender_email if json_files[0]["test"] else receiver_email
            msg["Subject"] =  json_files[0]["subject"]  

            for filename, content in attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(content)
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f"attachment; filename={filename}")
                msg.attach(part)

            time.sleep(5)

            html = mail_core(agency,json_files,model)

            msg.attach(MIMEText(html, "html"))
            
            try:
                # Connect to Gmail’s SMTP server
                server = smtplib.SMTP("smtp.gmail.com", 587)
                server.starttls()  # Secure connection
                server.login(sender_email,json_files[0]["password"] )  # Login with App Password
                server.sendmail(sender_email, msg["To"], msg.as_string())
                print(f"✅ Email for {agency["name"]} sent successfully!")
            except Exception as e:
                print(f"❌ Error for {agency["name"]}:", e)
            finally:
                server.quit()   
        

def main():
    if len(sys.argv)==2:
        
        json_file_names=["configuration","request"]
        json_files=[]

        for name in json_file_names:
            with open(f"data/{sys.argv[1]}/{name}_{sys.argv[1]}.json",'r') as file :
                json_files.append(json.load(file))

        data = location_parser(json_files[0]["place"],json_files[0]["distance"],json_files[0]["grid_size"],json_files[0]["query"],json_files[0]["test"])
        data= mail_finder(data)
        mail_sender(data,json_files)

    else:
        raise Exception("No directory name was provided")
    

if __name__ == "__main__":
    main()