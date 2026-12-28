import socket
import re
import logging
from django.conf import settings

logger = logging.getLogger(__name__)
host = settings.AMI_HOST
port = settings.AMI_PORT
username = settings.AMI_USER
password = settings.AMI_SECRET

def send_cmd(cmd,ext=False):
    try:
        if ext:
            ext = 'PJSIP/' + ext
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((host, port))
        s.send(("Action: Login\r\nUsername: " + username + "\r\nSecret: " + password + "\r\n\r\n").encode())
        s.recv(4096)
        s.send(cmd.encode())
        response = ""
        print("WORK")
        s.settimeout(5)

        try:
            #while True:
            while 'Channel: ' + ext not in response:
                data = s.recv(4096)
                if not data:
                    break
                response = data.decode('utf-8', errors='ignore')
                if "\r\n\r\n" in response:
                    break
        except s.timeout:
            print("REQUEST TIMEOUT")
            logger.error("LISTEN TIMEOUT")
            pass
        logger.error(f"Error getting channel:{response}")
        #i = 0
        #while 'Channel: ' + ext not in response:
        #    i += 1
        #    res = s.recv(1024)
        #    response = str(res)
        #s.close()
        return response
    except Exception as e:
        logger.error(f"Error getting channel: {e.args}")
        return None

def get_channel(exten):
    try:
        print("THE EXTEN: %s " % exten)
        res = send_cmd("Action: Command\r\nCommand: core show channels concise\r\n\r\n",exten)
        print("THE EXTEN2: %s " % res)
        pattern = "PJSIP/" + exten + "-[0-9a-fA-F]{8}"
    
        match = re.search(pattern,res, flags=re.IGNORECASE)
    
        if match:
            print("GETTING CHANNEL 1 %s" % match.group(0))
            return match.group(0)
        else:
            print("THERE IS NO FOUND CHANNEL")
            return None
    except Exception as e:
        logger.error(f"Error getting channel {e.args}")
        return False #f"Error occured {e.args}"
