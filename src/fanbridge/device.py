import serial, serial.tools.list_ports, time

class Controller:
    def __init__(self, port='auto', baud=115200):
        self.port=port; self.baud=baud; self.ser=None; self.rpm=None; self.last_status='unknown'
    def candidates(self):
        return [p.device for p in serial.tools.list_ports.comports()]
    def connect(self):
        ports=self.candidates() if self.port=='auto' else [self.port]
        found=[]
        for p in ports:
            s = None
            try:
                s=serial.Serial(p,self.baud,timeout=0.35,write_timeout=0.5)
                time.sleep(1.8); s.reset_input_buffer(); s.write(b'FANBRIDGE? 1\n'); s.flush()
                deadline=time.time()+1.2; lines=[]
                while time.time()<deadline:
                    line=s.readline().decode(errors='replace').strip()
                    if line: lines.append(line)
                if any(x.startswith('FANBRIDGE_DEVICE ') for x in lines):
                    found.append((p,s))
                    s = None
            except Exception:
                pass
            finally:
                if s is not None and s.is_open:
                    s.close()
        if len(found)>1:
            for _,s in found:s.close()
            raise RuntimeError('Multiple FanBridge controllers detected; disconnect all but one and retry')
        if not found: raise RuntimeError('No compatible FanBridge controller detected')
        self.port,self.ser=found[0]; return self
    def send(self, msg):
        if not self.ser or not self.ser.is_open: raise RuntimeError('Controller is not connected')
        self.ser.write((msg+'\n').encode()); self.ser.flush()
    def read_lines(self):
        if not self.ser: return
        while self.ser.in_waiting:
            line=self.ser.readline().decode(errors='replace').strip()
            if line.startswith('RPM '):
                try:self.rpm=int(line.split()[1])
                except ValueError:pass
            elif line in ('ACTIVE','INSTALLED'):self.last_status=line
    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
