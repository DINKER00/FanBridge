import json, os, glob, subprocess, time
from pathlib import Path

CONFIG = Path('/etc/fanbridge/config.json')
CONTROL = Path('/run/fanbridge/control.json')
DEFAULT = {
  "temperature_source":"balanced", "fan_count":3, "min_rpm":500, "max_rpm":2000,
  "profile":"balanced", "pwm_min":25, "pwm_max":100,
  "cpu_start":45, "cpu_full":80, "gpu_start":45, "gpu_full":80,
  "serial_port":"auto", "baudrate":115200, "tach_pulses_per_rev":2,
  "poll_interval":1.0
}

def load_config():
    if CONFIG.exists():
        data=json.loads(CONFIG.read_text())
        merged=DEFAULT.copy(); merged.update(data); return merged
    return DEFAULT.copy()

def cpu_temp():
    vals=[]
    for p in glob.glob('/sys/class/hwmon/hwmon*/temp*_input'):
        try:
            label=Path(p).with_name(Path(p).name.replace('_input','_label'))
            name=label.read_text().strip().lower() if label.exists() else ''
            hw=Path(p).parent/'name'
            chip=hw.read_text().strip().lower() if hw.exists() else ''
            if 'coretemp' in chip or 'package' in name or 'cpu' in name:
                v=float(Path(p).read_text().strip())/1000
                if -10 < v < 130: vals.append(v)
        except (OSError,ValueError): pass
    if not vals: raise RuntimeError('CPU temperature unavailable (coretemp hwmon not found)')
    return max(vals)

def gpu_temp():
    try:
        out=subprocess.check_output(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader,nounits'], text=True, stderr=subprocess.DEVNULL, timeout=2)
        vals=[float(x.strip()) for x in out.splitlines() if x.strip()]
        if not vals: raise RuntimeError()
        return max(vals)
    except Exception as e: raise RuntimeError('GPU temperature unavailable (nvidia-smi unavailable or no NVIDIA GPU)') from e

def get_temps(source):
    if source=='cpu': return {'cpu':cpu_temp()}
    if source=='gpu': return {'gpu':gpu_temp()}
    if source=='balanced': return {'cpu':cpu_temp(),'gpu':gpu_temp()}
    raise RuntimeError('Invalid temperature source')

def demand(t, start, full):
    if full <= start: raise RuntimeError('Temperature full threshold must exceed start threshold')
    x=max(0.0,min(1.0,(t-start)/(full-start)))
    return x*x*(3-2*x)

def calculate_pwm(temps,cfg):
    profile=cfg['profile'].lower()
    # Profile adjusts where the ramp begins; the emergency threshold remains the full threshold.
    shift={'quiet':7.0,'balanced':0.0,'cool':-7.0}.get(profile)
    if shift is None: raise RuntimeError('Invalid cooling profile')
    demands=[]
    if 'cpu' in temps: demands.append(demand(temps['cpu'],cfg['cpu_start']+shift,cfg['cpu_full']))
    if 'gpu' in temps: demands.append(demand(temps['gpu'],cfg['gpu_start']+shift,cfg['gpu_full']))
    x=max(demands)
    return round(cfg['pwm_min'] + x*(cfg['pwm_max']-cfg['pwm_min']))


def load_control():
    """Return the runtime override, defaulting to automatic mode."""
    try:
        data=json.loads(CONTROL.read_text())
        if data.get('mode') == 'manual':
            pwm=data.get('pwm')
            if isinstance(pwm, bool) or not isinstance(pwm, int) or not 0 <= pwm <= 100:
                raise ValueError('Invalid manual PWM value')
            return {'mode':'manual','pwm':pwm}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    return {'mode':'auto','pwm':None}
