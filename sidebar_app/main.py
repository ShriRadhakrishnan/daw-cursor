import customtkinter as ctk
import google.generativeai as genai
import mido
import time
import threading
import os
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv() # Load variables from .env file
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MIDI_PORT_NAME = "IAC Driver Bus 1"
ID_REQUEST = 0x10
ID_RESPONSE = 0x20

# Validate Key
if not GEMINI_API_KEY:
    print("ERROR: GEMINI_API_KEY not found in .env file")
else:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')

# --- BACKEND: MIDI COMMUNICATION ---
class DAWConnector:
    def find_ports(self):
        try:
            inputs = mido.get_input_names()
            outputs = mido.get_output_names()
            in_port = next((p for p in inputs if MIDI_PORT_NAME in p), None)
            out_port = next((p for p in outputs if MIDI_PORT_NAME in p), None)
            return in_port, out_port
        except:
            return None, None

    def get_context(self):
        in_name, out_name = self.find_ports()
        if not in_name or not out_name:
            return "Error: IAC Driver not found."

        try:
            with mido.open_output(out_name) as outport, mido.open_input(in_name) as inport:
                for _ in inport.iter_pending(): pass

                msg = mido.Message('sysex', data=(ID_REQUEST, *[ord(c) for c in "GET_CONTEXT"]))
                outport.send(msg)
                
                start_time = time.time()
                while time.time() - start_time < 2.0:
                    for msg in inport.iter_pending():
                        if msg.type == 'sysex' and len(msg.data) > 0:
                            if msg.data[0] == ID_RESPONSE:
                                return bytes(msg.data[1:]).decode('utf-8')
                    time.sleep(0.05)
                return "No Context (FL Studio didn't reply)"
        except Exception as e:
            return f"Connection Error: {e}"

# --- FRONTEND: THE SIDEBAR UI ---
class SidebarApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.daw = DAWConnector()
        
        self.title("DAW Cursor")
        self.geometry("400x650")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.chat_box = ctk.CTkTextbox(self, wrap="word", font=("Arial", 14))
        self.chat_box.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.chat_box.configure(state="disabled") 

        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        
        self.entry = ctk.CTkEntry(self.input_frame, placeholder_text="Ask about your project...")
        self.entry.pack(side="left", fill="x", expand=True, padx=(5, 5), pady=5)
        self.entry.bind("<Return>", self.start_query)

        self.send_btn = ctk.CTkButton(self.input_frame, text="Ask", width=60, command=self.start_query)
        self.send_btn.pack(side="right", padx=(0, 5), pady=5)

    def print_to_chat(self, sender, text):
        self.chat_box.configure(state="normal")
        if sender == "You":
            self.chat_box.insert("end", f"\nYou: {text}\n", "user")
        else:
            self.chat_box.insert("end", f"\nCursor: {text}\n", "ai")
        self.chat_box.configure(state="disabled")
        self.chat_box.see("end")

    def start_query(self, event=None):
        question = self.entry.get()
        if not question: return
        
        self.entry.delete(0, "end")
        self.print_to_chat("You", question)
        threading.Thread(target=self.process_query, args=(question,)).start()

    def process_query(self, question):
        if not GEMINI_API_KEY:
            self.print_to_chat("AI", "Error: Missing API Key in .env file")
            return

        context = self.daw.get_context()
        print(f"DEBUG Context: {context}") 

        try:
            prompt = (
                f"You are an expert music production assistant inside FL Studio.\n"
                f"CURRENT PROJECT STATE: {context}\n"
                f"USER QUESTION: {question}\n"
                f"Provide a short, specific, actionable tip."
            )
            
            response = model.generate_content(prompt)
            answer = response.text
            self.print_to_chat("AI", answer)
            
        except Exception as e:
            self.print_to_chat("AI", f"Error: {e}")

if __name__ == "__main__":
    app = SidebarApp()
    app.mainloop()