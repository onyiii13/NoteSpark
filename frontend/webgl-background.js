(() => {
  const canvas = document.querySelector("[data-webgl-background]");
  if (!(canvas instanceof HTMLCanvasElement)) return;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const gl = canvas.getContext("webgl");
  if (!gl) return;

  const vertexSource = `
    attribute vec2 a_position;
    varying vec2 v_texCoord;
    void main() {
      v_texCoord = a_position * 0.5 + 0.5;
      gl_Position = vec4(a_position, 0.0, 1.0);
    }
  `;

  const fragmentSource = `
    precision highp float;
    uniform float u_time;
    uniform float u_lightMode;
    uniform vec2 u_resolution;
    uniform vec2 u_mouse;
    varying vec2 v_texCoord;

    vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
    vec2 mod289(vec2 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
    vec3 permute(vec3 x) { return mod289(((x * 34.0) + 1.0) * x); }

    float snoise(vec2 v) {
      const vec4 C = vec4(0.211324865405187, 0.366025403784439, -0.577350269189626, 0.024390243902439);
      vec2 i = floor(v + dot(v, C.yy));
      vec2 x0 = v - i + dot(i, C.xx);
      vec2 i1 = x0.x > x0.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
      vec4 x12 = x0.xyxy + C.xxzz;
      x12.xy -= i1;
      i = mod289(i);
      vec3 p = permute(permute(i.y + vec3(0.0, i1.y, 1.0)) + i.x + vec3(0.0, i1.x, 1.0));
      vec3 m = max(0.5 - vec3(dot(x0, x0), dot(x12.xy, x12.xy), dot(x12.zw, x12.zw)), 0.0);
      m *= m;
      m *= m;
      vec3 x = 2.0 * fract(p * C.www) - 1.0;
      vec3 h = abs(x) - 0.5;
      vec3 ox = floor(x + 0.5);
      vec3 a0 = x - ox;
      m *= 1.79284291400159 - 0.85373472095314 * (a0 * a0 + h * h);
      vec3 g;
      g.x = a0.x * x0.x + h.x * x0.y;
      g.yz = a0.yz * x12.xz + h.yz * x12.yw;
      return 130.0 * dot(m, g);
    }

    void main() {
      vec2 uv = v_texCoord;
      vec2 aspect = vec2(u_resolution.x / max(u_resolution.y, 1.0), 1.0);
      vec2 p = (uv - 0.5) * aspect;
      vec2 mouseNorm = (u_mouse / max(u_resolution, vec2(1.0))) - 0.5;
      mouseNorm.x *= aspect.x;
      float mouseInfluence = (1.0 - smoothstep(0.0, 0.6, length(p - mouseNorm))) * 0.2;
      float t = u_time * 0.18;

      float n1 = snoise(p * 1.5 + vec2(t * 0.7, t * 0.5));
      float n2 = snoise(p * 2.2 - vec2(t * 0.4, -t * 0.6) + vec2(n1 * 0.5));
      float n3 = snoise(p * 3.5 + vec2(n2 * 0.6, t * 0.3));

      vec3 bgNavy = mix(vec3(0.024, 0.055, 0.125), vec3(0.91, 0.93, 0.97), u_lightMode);
      vec3 cViolet = mix(vec3(0.73, 0.62, 1.0), vec3(0.38, 0.27, 0.58), u_lightMode);
      vec3 cIndigo = mix(vec3(0.20, 0.24, 0.48), vec3(0.30, 0.36, 0.50), u_lightMode);
      vec3 cDeep = mix(vec3(0.12, 0.04, 0.32), vec3(0.36, 0.27, 0.46), u_lightMode);

      vec2 blob1 = vec2(sin(t * 0.8) * 0.5, cos(t * 0.6) * 0.4);
      vec2 blob2 = vec2(cos(t * 0.7) * 0.6, sin(t * 0.9) * 0.5);
      vec2 blob3 = vec2(sin(t * 0.5 + 2.0) * 0.4, cos(t * 0.8 + 1.0) * 0.4);
      float d1 = length(p - blob1);
      float d2 = length(p - blob2);
      float d3 = length(p - blob3);
      float glow1 = 1.0 - smoothstep(0.05, 0.9, d1 + n1 * 0.25);
      float glow2 = 1.0 - smoothstep(0.05, 0.85, d2 + n2 * 0.25);
      float glow3 = 1.0 - smoothstep(0.05, 0.75, d3 + n3 * 0.2);
      float wave = pow(sin((p.x + p.y + n2 * 0.3) * 6.0 + t * 2.0) * 0.5 + 0.5, 4.0) * 0.15;

      vec3 col = bgNavy;
      col += cDeep * (glow1 * 0.8 + glow2 * 0.5);
      col = mix(col, cViolet, glow1 * 0.35 + mouseInfluence * 0.2);
      col = mix(col, cViolet, glow2 * 0.14);
      col = mix(col, cIndigo, glow3 * 0.12);
      col += cViolet * wave * (glow1 + 0.2);
      float vignette = 1.0 - smoothstep(0.3, 1.2, length(p));
      col = mix(bgNavy, col, vignette);
      col = mix(bgNavy, col, 0.68);
      gl_FragColor = vec4(col, 1.0);
    }
  `;

  function createShader(type, source) {
    const shader = gl.createShader(type);
    if (!shader) {
      console.error("Could not create the shared background shader.");
      return null;
    }
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      console.error("Could not compile the shared background shader:", gl.getShaderInfoLog(shader));
      gl.deleteShader(shader);
      return null;
    }
    return shader;
  }

  const vertexShader = createShader(gl.VERTEX_SHADER, vertexSource);
  const fragmentShader = createShader(gl.FRAGMENT_SHADER, fragmentSource);
  if (!vertexShader || !fragmentShader) return;

  const program = gl.createProgram();
  if (!program) {
    console.error("Could not create the shared background shader program.");
    return;
  }
  gl.attachShader(program, vertexShader);
  gl.attachShader(program, fragmentShader);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    console.error("Could not link the shared background shader:", gl.getProgramInfoLog(program));
    gl.deleteProgram(program);
    return;
  }

  const buffer = gl.createBuffer();
  if (!buffer) {
    console.error("Could not create the shared background geometry.");
    gl.deleteProgram(program);
    return;
  }
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, "a_position");
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);

  const timeUniform = gl.getUniformLocation(program, "u_time");
  const lightModeUniform = gl.getUniformLocation(program, "u_lightMode");
  const resolutionUniform = gl.getUniformLocation(program, "u_resolution");
  const mouseUniform = gl.getUniformLocation(program, "u_mouse");
  const mouse = { x: 0, y: 0 };
  const frameInterval = 1000 / 24;
  let animationFrame = null;
  let lastFrameTime = 0;

  function syncSize() {
    const width = canvas.clientWidth || window.innerWidth;
    const height = canvas.clientHeight || window.innerHeight;
    const renderWidth = Math.round(width * 0.75);
    const renderHeight = Math.round(height * 0.75);
    if (canvas.width !== renderWidth || canvas.height !== renderHeight) {
      canvas.width = renderWidth;
      canvas.height = renderHeight;
    }
  }

  function render(timestamp) {
    if (timestamp > 0 && timestamp - lastFrameTime < frameInterval) {
      if (!reducedMotion && !document.hidden) {
        animationFrame = requestAnimationFrame(render);
      }
      return;
    }
    lastFrameTime = timestamp;
    syncSize();
    gl.viewport(0, 0, canvas.width, canvas.height);
    if (timeUniform) gl.uniform1f(timeUniform, timestamp * 0.001);
    if (lightModeUniform) gl.uniform1f(lightModeUniform, document.documentElement.classList.contains("light") ? 1 : 0);
    if (resolutionUniform) gl.uniform2f(resolutionUniform, canvas.width, canvas.height);
    if (mouseUniform) gl.uniform2f(mouseUniform, mouse.x, mouse.y);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (!reducedMotion && !document.hidden) {
      animationFrame = requestAnimationFrame(render);
    }
  }

  function resume() {
    if (!document.hidden && !reducedMotion && animationFrame === null) {
      animationFrame = requestAnimationFrame(render);
    }
  }

  syncSize();
  render(0);
  window.addEventListener("resize", () => {
    syncSize();
    if (reducedMotion) render(0);
  }, { passive: true });
  if (reducedMotion) {
    new MutationObserver(() => render(0)).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  }
  window.addEventListener("mousemove", (event) => {
    const rect = canvas.getBoundingClientRect();
    if (rect.width && rect.height) {
      mouse.x = ((event.clientX - rect.left) / rect.width) * canvas.width;
      mouse.y = (1 - (event.clientY - rect.top) / rect.height) * canvas.height;
    }
  }, { passive: true });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && animationFrame !== null) {
      cancelAnimationFrame(animationFrame);
      animationFrame = null;
    } else {
      resume();
    }
  });
  canvas.addEventListener("webglcontextlost", (event) => {
    event.preventDefault();
    if (animationFrame !== null) cancelAnimationFrame(animationFrame);
    animationFrame = null;
  });
})();
