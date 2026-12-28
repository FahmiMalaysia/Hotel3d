class SoundEngine {
  private ctx: AudioContext | null = null;
  private muted = false;
  private ambienceSrc: AudioBufferSourceNode | null = null;
  private ambienceGain: GainNode | null = null;
  private ambienceZone = '';
  private noiseBuffer: AudioBuffer | null = null;

  private ensureContext(): AudioContext | null {
    if (this.muted || typeof window === 'undefined') return null;
    if (!this.ctx) {
      const AC = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  private getNoise(ctx: AudioContext): AudioBuffer {
    if (!this.noiseBuffer || this.noiseBuffer.sampleRate !== ctx.sampleRate) {
      const len = ctx.sampleRate * 2;
      const buf = ctx.createBuffer(1, len, ctx.sampleRate);
      const data = buf.getChannelData(0);
      for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
      this.noiseBuffer = buf;
    }
    return this.noiseBuffer;
  }

  // C4: ambient room-tone bed — soft filtered HVAC hum, crossfaded by zone type.
  // 'lobby' is a touch livelier; rooms get a hushed tone. Empty zone = silence.
  public setAmbience(zone: 'lobby' | 'room' | 'corridor' | 'none'): void {
    if (zone === this.ambienceZone) return;
    this.ambienceZone = zone;
    const ctx = this.ensureContext();
    if (!ctx) return;
    if (this.ambienceSrc) {
      try {
        this.ambienceSrc.stop();
      } catch {
        /* already stopped */
      }
      this.ambienceSrc.disconnect();
      this.ambienceSrc = null;
    }
    if (zone === 'none') return;
    const src = ctx.createBufferSource();
    src.buffer = this.getNoise(ctx);
    src.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = zone === 'lobby' ? 340 : zone === 'corridor' ? 240 : 170;
    const gain = ctx.createGain();
    const targetVol = zone === 'lobby' ? 0.014 : zone === 'corridor' ? 0.009 : 0.006;
    gain.gain.setValueAtTime(0.0001, ctx.currentTime);
    gain.gain.linearRampToValueAtTime(targetVol, ctx.currentTime + 1.2);
    src.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);
    src.start();
    this.ambienceSrc = src;
    this.ambienceGain = gain;
  }

  public stopAmbience(): void {
    this.setAmbience('none');
    this.ambienceGain = null;
  }

  public isMuted(): boolean {
    return this.muted;
  }

  public setMuted(m: boolean): void {
    this.muted = m;
  }

  public toggleMute(): boolean {
    this.muted = !this.muted;
    return this.muted;
  }

  private playTone(
    freq: number,
    duration: number,
    type: OscillatorType = 'sine',
    volume = 0.08,
    endFreq?: number
  ): void {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    if (endFreq !== undefined) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(20, endFreq), now + duration);
    }
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(volume, now + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + duration + 0.02);
  }

  public footstep(hard = true): void {
    const jitter = 0.92 + Math.random() * 0.16;
    this.playTone((hard ? 130 : 95) * jitter, 0.06, 'triangle', 0.032, 55 * jitter);
  }

  public cameraShutter(): void {
    this.playTone(900, 0.04, 'square', 0.05, 180);
    setTimeout(() => this.playTone(620, 0.05, 'triangle', 0.04, 140), 45);
  }

  public flashlightClick(): void {
    this.playTone(540, 0.045, 'square', 0.04, 240);
  }

  public cleanScrub(): void {
    this.playTone(320 + Math.random() * 140, 0.08, 'sawtooth', 0.014, 200);
  }

  public cleanDone(): void {
    this.playTone(523.25, 0.12, 'sine', 0.07);
    setTimeout(() => this.playTone(659.25, 0.14, 'sine', 0.07), 85);
    setTimeout(() => this.playTone(783.99, 0.22, 'sine', 0.06), 170);
  }

  public boxPickup(): void {
    this.playTone(180, 0.09, 'triangle', 0.07, 290);
  }

  public boxPlace(): void {
    this.playTone(260, 0.12, 'triangle', 0.08, 120);
    setTimeout(() => this.playTone(440, 0.14, 'sine', 0.05, 580), 90);
  }

  public pcChime(): void {
    this.playTone(440, 0.14, 'sine', 0.055);
    setTimeout(() => this.playTone(554.37, 0.16, 'sine', 0.055), 95);
    setTimeout(() => this.playTone(659.25, 0.26, 'sine', 0.045), 190);
  }

  public purchase(): void {
    this.playTone(740, 0.09, 'sine', 0.065);
    setTimeout(() => this.playTone(988, 0.18, 'sine', 0.065), 80);
  }

  public bell(): void {
    this.playTone(880, 0.35, 'sine', 0.065);
    setTimeout(() => this.playTone(1318.5, 0.28, 'sine', 0.04), 60);
  }

  public error(): void {
    this.playTone(220, 0.12, 'sawtooth', 0.05, 160);
  }

  // Verb-specific one-shots (audit C4): doors no longer share the pickup blip,
  // painting gets a spray burst, installs get a drill chirp, cash gets a cha-ching.
  public doorOpen(): void {
    const ctx = this.ensureContext();
    if (!ctx) return;
    this.playTone(180, 0.16, 'sawtooth', 0.028, 260); // hinge creak sweep
    setTimeout(() => this.playTone(90, 0.05, 'triangle', 0.04, 60), 130);
  }

  public doorClose(): void {
    this.playTone(120, 0.07, 'triangle', 0.075, 55);
    setTimeout(() => this.playTone(70, 0.05, 'sine', 0.05, 45), 55);
  }

  public paintSpray(): void {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const src = ctx.createBufferSource();
    src.buffer = this.getNoise(ctx);
    const hp = ctx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = 2400;
    const g = ctx.createGain();
    const now = ctx.currentTime;
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.05, now + 0.05);
    g.gain.linearRampToValueAtTime(0.03, now + 0.5);
    g.gain.linearRampToValueAtTime(0.0001, now + 0.75);
    src.connect(hp);
    hp.connect(g);
    g.connect(ctx.destination);
    src.start(now);
    src.stop(now + 0.8);
  }

  public install(): void {
    this.playTone(480, 0.05, 'square', 0.045, 320);
    setTimeout(() => this.playTone(360, 0.05, 'square', 0.045, 260), 90);
    setTimeout(() => this.playTone(300, 0.09, 'triangle', 0.05, 120), 180);
  }

  public cash(): void {
    this.playTone(880, 0.08, 'sine', 0.06);
    setTimeout(() => this.playTone(1320, 0.14, 'sine', 0.055), 70);
    setTimeout(() => this.playTone(1760, 0.12, 'sine', 0.03), 140);
  }
}

export const soundEngine = new SoundEngine();
