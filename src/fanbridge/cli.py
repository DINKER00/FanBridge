import argparse,json,sys,time,os
from pathlib import Path
from . import __version__
from .core import load_config,CONFIG,CONTROL,load_control,get_temps,calculate_pwm
from .device import Controller

def setup():
    cfg=load_config()
    def ask(label,default=None,cast=str):
        prompt=f'{label} [{default}]: ' if default is not None else f'{label}: '
        raw=input(prompt).strip()
        if not raw and default is None:
            raise SystemExit(f'A value is required for {label}')
        try:return cast(raw) if raw else default
        except Exception: raise SystemExit(f'Invalid value for {label}')
    cfg['temperature_source']=ask('Temperature source (cpu/gpu/balanced)','balanced').lower()
    if cfg['temperature_source'] not in ('cpu','gpu','balanced'): raise SystemExit('Choose cpu, gpu or balanced')
    cfg['fan_count']=ask('Connected fan count (metadata only)',cast=int)
    cfg['min_rpm']=ask('Minimum RPM reference (metadata only)',cast=int)
    cfg['max_rpm']=ask('Maximum RPM reference (metadata only)',cast=int)
    cfg['profile']=ask('Cooling profile (quiet/balanced/cool)').lower()
    if cfg['fan_count']<1 or cfg['min_rpm']<0 or cfg['max_rpm']<=cfg['min_rpm']: raise SystemExit('Fan count/RPM range is invalid')
    if cfg['profile'] not in ('quiet','balanced','cool'): raise SystemExit('Invalid cooling profile')
    dev=Controller(cfg['serial_port'],cfg['baudrate']).connect(); dev.close()
    # Validate the selected temperature source before saving.
    get_temps(cfg['temperature_source'])
    CONFIG.parent.mkdir(parents=True,exist_ok=True); CONFIG.write_text(json.dumps(cfg,indent=2)+'\n'); CONFIG.chmod(0o640)
    print(f'Configuration saved to {CONFIG}. Enable/restart fanbridge.service to activate.')

def set_speed(value):
    cfg=load_config()
    if value.lower() == 'auto':
        try:
            CONTROL.unlink()
        except FileNotFoundError:
            pass
        print('Automatic temperature-based fan control enabled.')
        return
    try:
        pwm=int(value,10)
    except ValueError:
        raise SystemExit('PWM must be an integer percentage within the configured limits, or auto')
    lower=int(cfg.get('pwm_min',0)); upper=int(cfg.get('pwm_max',100))
    if not lower <= pwm <= upper:
        raise SystemExit(f'PWM must be between the configured limits of {lower} and {upper} percent')
    CONTROL.parent.mkdir(parents=True,exist_ok=True)
    temporary=CONTROL.with_name(CONTROL.name+'.tmp')
    temporary.write_text(json.dumps({'mode':'manual','pwm':pwm})+'\n')
    os.chmod(temporary,0o640)
    os.replace(temporary,CONTROL)
    print(f"Manual fan PWM set to {pwm}%. Run 'sudo fanbridge set auto' to return to automatic control.")


def main():
    p=argparse.ArgumentParser(prog='fanbridge'); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('setup'); sub.add_parser('status'); sub.add_parser('temperature'); sub.add_parser('speed'); sub.add_parser('stop'); sub.add_parser('restart'); sub.add_parser('config'); sub.add_parser('version')
    set_parser=sub.add_parser('set',help='Set a manual PWM percentage or return to automatic mode')
    set_parser.add_argument('value',help='PWM percentage within configured limits, or auto')
    a=p.parse_args()
    if a.cmd=='setup':setup();return
    if a.cmd=='version':print(__version__);return
    if a.cmd=='set':set_speed(a.value);return
    if a.cmd=='config':print(json.dumps(load_config(),indent=2));return
    if a.cmd=='temperature':print(json.dumps(get_temps(load_config()['temperature_source']),indent=2));return
    if a.cmd in ('stop','restart'):
        import subprocess
        subprocess.run(['systemctl',a.cmd,'fanbridge.service'],check=True);return
    cfg=load_config(); d=Controller(cfg['serial_port'],cfg['baudrate']).connect()
    try:
        d.send('PING'); time.sleep(.1);d.read_lines()
        if a.cmd=='speed':
            control=load_control()
            command=f"{control['pwm']}% (manual)" if control['mode']=='manual' else 'automatic (temperature-based)'
            print(f"Commanded PWM: {command}; measured RPM: {d.rpm if d.rpm is not None else 'not reported'}")
        else:
            print(f"Controller: {d.port}\nTemperature: {get_temps(cfg['temperature_source'])}\nMeasured RPM: {d.rpm if d.rpm is not None else 'not reported'}")
    finally:d.close()
if __name__=='__main__':main()
