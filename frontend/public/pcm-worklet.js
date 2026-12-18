class PcmWorklet extends AudioWorkletProcessor {
  constructor() {
    super();
    this.samples = [];
    this.phase = 0;
    this.sum = 0;
    this.count = 0;
    this.port.onmessage = event => {
      if (event.data !== "flush") return;
      if (this.samples.length) {
        const chunk = new Int16Array(this.samples.splice(0));
        this.port.postMessage(chunk.buffer, [chunk.buffer]);
      }
      this.port.postMessage("flushed");
    };
  }
  process(inputs, outputs) {
    const input = inputs[0]?.[0];
    if (input) {
      for (let i = 0; i < input.length; i += 1) {
        this.sum += input[i];
        this.count += 1;
        this.phase += 16000 / sampleRate;
        if (this.phase >= 1) {
          const value = Math.max(-1, Math.min(1, this.sum / this.count));
          this.samples.push(Math.round(value * 32767));
          this.sum = 0;
          this.count = 0;
          this.phase -= 1;
        }
      }
      if (this.samples.length >= 3200) {
        const chunk = new Int16Array(this.samples.splice(0, 3200));
        this.port.postMessage(chunk.buffer, [chunk.buffer]);
      }
    }
    for (const output of outputs) for (const channel of output) channel.fill(0);
    return true;
  }
}
registerProcessor("saidtwice-pcm-capture", PcmWorklet);
