class SoundEngine {
  private ctx: AudioContext | null = null;
  private muted = false;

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
}

export const soundEngine = new SoundEngine();
