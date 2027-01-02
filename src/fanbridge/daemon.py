import time, signal, sys, serial
from .core import load_config,load_control,get_temps,calculate_pwm
from .device import Controller

def run():
    cfg=load_config(); dev=Controller(cfg['serial_port'],cfg['baudrate']).connect()
    dev.send('INSTALLED')
    running=True
    controller_active=False
    def stop(*_):
        nonlocal running; running=False
    signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
    last_pwm=None
    try:
        while running:
            try:
                control=load_control()
                if control['mode']=='manual':
                    pwm=control['pwm']
                else:
                    temps=get_temps(cfg['temperature_source'])
                    pwm=calculate_pwm(temps,cfg)
                # Re-arm the firmware watchdog after a previous safety STOP.
                if not controller_active:
                    dev.send('ACTIVE')
                    controller_active=True
                if pwm != last_pwm:
                    dev.send(f'SET_PWM {pwm}')
                    last_pwm=pwm
                dev.send('PING')
                dev.read_lines()
            except serial.SerialException:
                raise
            except Exception as e:
                print(f'fanbridge: safety fault: {e}',file=sys.stderr,flush=True)
                try: dev.send('STOP')
                except Exception: pass
                controller_active=False
                last_pwm=None
                time.sleep(2)
            time.sleep(max(.2,float(cfg['poll_interval'])))
    finally:
        try: dev.send('STOP')
        except Exception: pass
        dev.close()

if __name__ == "__main__":
    run()
