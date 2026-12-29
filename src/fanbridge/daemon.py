import time, signal, sys
from .core import load_config,get_temps,calculate_pwm
from .device import Controller

def run():
    cfg=load_config(); dev=Controller(cfg['serial_port'],cfg['baudrate']).connect()
    dev.send('INSTALLED'); time.sleep(.15); dev.send('ACTIVE')
    running=True
    def stop(*_):
        nonlocal running; running=False
    signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
    last_pwm=None
    try:
        while running:
            try:
                temps=get_temps(cfg['temperature_source'])
                pwm=calculate_pwm(temps,cfg)
                # A failed/invalid sensor read exits to firmware watchdog full-speed state.
                if not dev.last_status == 'ACTIVE': dev.send('ACTIVE'); dev.last_status='ACTIVE'
                if pwm != last_pwm: dev.send(f'SET_PWM {pwm}'); last_pwm=pwm
                dev.send('PING'); dev.read_lines()
            except Exception as e:
                print(f'fanbridge: safety fault: {e}',file=sys.stderr,flush=True)
                try: dev.send('STOP')
                except Exception: pass
                time.sleep(2)
            time.sleep(max(.2,float(cfg['poll_interval'])))
    finally: dev.close()

if __name__ == '__main__':
    run()
