# name=DAW Cursor Server
# url=https://github.com/ShriRadhakrishnan/daw-cursor

import mixer
import transport
import ui
import device
import midi

# --- PROTOCOL CONFIG ---
ID_REQUEST = 0x10   # Messages FROM Sidebar
ID_RESPONSE = 0x20  # Messages FROM FL Studio

def OnInit():
    print("DAW Cursor: MIDI Sysex Server Ready")

def OnSysEx(event):
    """
    Called when FL Studio receives a SysEx message.
    """
    try:
        data = [x for x in event.sysex]
        
        # Check if message is a REQUEST (ID 0x10)
        # Structure: [F0, ID, ... data ..., F7]
        if len(data) > 3 and data[1] == ID_REQUEST:
            
            # Decode text (Skip F0 and ID)
            message_bytes = bytearray(data[2:-1])
            command = message_bytes.decode('utf-8')
            
            print(f"DAW Cursor Received: {command}")
            
            if command == "GET_CONTEXT":
                send_context()
                
    except Exception as e:
        print(f"Error handling SysEx: {e}")

def send_context():
    try:
        # 1. Gather Context
        track_index = mixer.trackNumber()
        track_name = mixer.getTrackName(track_index)
        bpm = mixer.getCurrentTempo()
        
        response_text = f"Track: {track_name} | BPM: {bpm}"
        response_bytes = [ord(c) for c in response_text]
        
        # 2. Construct Response with ID_RESPONSE (0x20)
        # F0 + ID + Data + F7
        full_message = [0xF0, ID_RESPONSE] + response_bytes + [0xF7]
        
        device.midiOutSysex(bytes(full_message))
        print(f"DAW Cursor: Sent response")
        
    except Exception as e:
        print(f"Error sending context: {e}")