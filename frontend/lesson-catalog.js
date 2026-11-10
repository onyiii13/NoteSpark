/* NoteSpark lesson catalog, shared by library.html, lessons.html and watch.html. */
(function () {
  /* ------------------------------------------------------------------
     ADD YOUR VIDEOS HERE.
     One line per video. `cat` must be: circuit | physical | digital
     `art` (0, 1 or 2) picks which course illustration is used.
     The card links to watch.html?id=<id>
  ------------------------------------------------------------------ */
  var LESSONS = [
    // Circuit Theory (green)
    { id: 'circuit-theory-1', cat: 'circuit', art: 0, icon: 'analytics',     title: 'Circuit Analysis Made Easy',     desc: 'Learn how to solve complex circuits step-by-step using simple methods.', time: '45 MINS', lesson: '04' },
    { id: 'circuit-theory-2', cat: 'circuit', art: 1, icon: 'device_hub',     title: "Ohm's Law and Resistor Networks", desc: 'Series, parallel and mixed resistor networks, solved without the confusion.', time: '32 MINS', lesson: '01' },
    { id: 'circuit-theory-3', cat: 'circuit', art: 0, icon: 'electric_bolt',  title: "Kirchhoff's Laws in Practice",   desc: 'Apply the current and voltage laws to real multi-loop circuits.', time: '40 MINS', lesson: '02' },
    { id: 'circuit-theory-4', cat: 'circuit', art: 1, icon: 'account_tree',   title: 'Thevenin and Norton Equivalents', desc: 'Shrink any complicated network into one source and one resistor.', time: '50 MINS', lesson: '05' },
    { id: 'circuit-theory-5', cat: 'circuit', art: 2, icon: 'show_chart',     title: 'RC and RL Transient Response',   desc: 'See how capacitors and inductors charge, discharge and settle over time.', time: '55 MINS', lesson: '07' },
    { id: 'circuit-theory-6', cat: 'circuit', art: 2, icon: 'waves',          title: 'AC Circuits and Phasors',        desc: 'Turn sinusoids into simple vectors and analyse AC circuits with ease.', time: '1 HOUR',  lesson: '09' },

    // Physical Electronics (orange)
    { id: 'physical-electronics-1', cat: 'physical', art: 2, icon: 'texture',         title: 'How Chips Work',                  desc: 'A deep dive into how electronics move and control electricity.', time: '58 MINS', lesson: '12' },
    { id: 'physical-electronics-2', cat: 'physical', art: 0, icon: 'grain',           title: 'Semiconductors and Energy Bands', desc: 'Why silicon conducts a little, and how the band gap explains it.', time: '48 MINS', lesson: '01' },
    { id: 'physical-electronics-3', cat: 'physical', art: 1, icon: 'blur_on',         title: 'The PN Junction Diode',           desc: 'What happens at the boundary of P-type and N-type material.', time: '42 MINS', lesson: '03' },
    { id: 'physical-electronics-4', cat: 'physical', art: 0, icon: 'memory',          title: 'Doping and Carrier Transport',    desc: 'How impurities create electrons and holes, and how they drift and diffuse.', time: '38 MINS', lesson: '02' },
    { id: 'physical-electronics-5', cat: 'physical', art: 1, icon: 'developer_board', title: 'How a BJT Amplifies',             desc: 'Follow the carriers through a bipolar transistor, one region at a time.', time: '50 MINS', lesson: '05' },
    { id: 'physical-electronics-6', cat: 'physical', art: 2, icon: 'memory',          title: 'MOSFETs from the Inside',         desc: 'Build the channel, switch it on, and see why modern chips rely on it.', time: '1 HOUR',  lesson: '07' },

    // Digital Electronics (purple)
    { id: 'digital-electronics-1', cat: 'digital', art: 0, icon: 'toggle_on',   title: 'Logic Gates from Scratch',        desc: 'AND, OR, NOT and friends: build every gate and read its truth table.', time: '30 MINS', lesson: '01' },
    { id: 'digital-electronics-2', cat: 'digital', art: 1, icon: 'data_object', title: 'Boolean Algebra and Simplification', desc: 'Shrink big logic expressions into small, cheap circuits.', time: '44 MINS', lesson: '02' },
    { id: 'digital-electronics-3', cat: 'digital', art: 1, icon: 'calculate',   title: 'Binary Arithmetic and Adders',    desc: 'Count, add and subtract in binary, then build the adder circuit.', time: '36 MINS', lesson: '03' },
    { id: 'digital-electronics-4', cat: 'digital', art: 2, icon: 'swap_horiz',  title: 'Flip-Flops and Latches',          desc: 'The tiny circuits that remember a single bit.', time: '47 MINS', lesson: '04' },
    { id: 'digital-electronics-5', cat: 'digital', art: 2, icon: 'pin',         title: 'Counters and Registers',          desc: 'Chain flip-flops together to count pulses and store whole numbers.', time: '52 MINS', lesson: '06' },
    { id: 'digital-electronics-6', cat: 'digital', art: 0, icon: 'schema',      title: 'Finite State Machines',           desc: 'Design circuits that follow a sequence, like a traffic light.', time: '1 HOUR',  lesson: '08' }
  ];

  var CATS = {
    circuit:  { label: 'Circuits',  cls: 'cat-circuit'  },
    physical: { label: 'Physical',  cls: 'cat-physical' },
    digital:  { label: 'Digital',   cls: 'cat-digital'  }
  };

  /* Course-specific illustrations (inline SVG, so nothing to download) */
  var S = '<svg viewBox="0 0 400 224" xmlns="http://www.w3.org/2000/svg" role="img" aria-hidden="true" preserveAspectRatio="xMidYMid meet">';
  var G = '<g fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">';
  var T = 'fill="currentColor" font-family="Space Grotesk, sans-serif" font-weight="700"';
  var ART = {
    circuit: [
      // series loop: battery + resistor
      S + G + '<path d="M70 60V102M50 102H90M58 118H82M70 118V164H330V60H220M70 60H140l10-20 20 40 20-40 20 40 10-20"/></g>' +
          '<text x="100" y="98" font-size="18" ' + T + '>+</text><text x="104" y="144" font-size="18" ' + T + '>\u2212</text></svg>',
      // parallel branches: resistors + capacitor
      S + G + '<path d="M60 60H320M60 164H320M60 60V100M44 100H76M52 116H68M60 116V164"/>' +
          '<path d="M130 60V84l-14 8 28 16-28 16 28 16-14 8V164"/><path d="M210 60V84l-14 8 28 16-28 16 28 16-14 8V164"/>' +
          '<path d="M290 60V102M268 102H312M268 122H312M290 122V164"/></g></svg>',
      // RC charging curve
      S + G + '<path d="M60 190H350M60 190V34"/><path d="M60 190C100 80 160 52 350 48"/>' +
          '<path stroke-dasharray="6 7" opacity=".6" d="M60 48H350M128 190V96"/></g>' +
          '<text x="334" y="208" font-size="16" ' + T + '>t</text><text x="70" y="44" font-size="16" ' + T + '>V</text><text x="118" y="210" font-size="16" ' + T + '>\u03C4</text></svg>'
    ],
    physical: [
      // energy bands
      S + '<g fill="currentColor"><rect x="60" y="34" width="280" height="40" rx="4" opacity=".28"/><rect x="60" y="150" width="280" height="40" rx="4" opacity=".28"/>' +
          '<circle cx="110" cy="54" r="6"/><circle cx="170" cy="46" r="6"/><circle cx="250" cy="58" r="6"/><circle cx="305" cy="48" r="6"/></g>' + G +
          '<circle cx="130" cy="170" r="6"/><circle cx="210" cy="176" r="6"/><circle cx="280" cy="166" r="6"/><path d="M200 82V142M192 90l8-10 8 10M192 134l8 10 8-10"/></g>' +
          '<text x="218" y="118" font-size="20" ' + T + '>Eg</text></svg>',
      // PN junction
      S + '<g fill="currentColor"><rect x="60" y="70" width="140" height="90" rx="4" opacity=".2"/><rect x="200" y="70" width="140" height="90" rx="4" opacity=".34"/><rect x="170" y="70" width="60" height="90" opacity=".3"/></g>' + G +
          '<path d="M30 115H60M340 115H370"/><rect x="60" y="70" width="280" height="90" rx="4"/></g>' +
          '<text x="104" y="128" font-size="36" ' + T + '>P</text><text x="268" y="128" font-size="36" ' + T + '>N</text>' +
          '<text x="176" y="124" font-size="24" ' + T + '>\u2212</text><text x="206" y="124" font-size="24" ' + T + '>+</text></svg>',
      // MOSFET cross-section
      S + '<g fill="currentColor"><rect x="50" y="130" width="300" height="60" rx="4" opacity=".18"/><rect x="80" y="112" width="70" height="40" rx="3" opacity=".42"/><rect x="250" y="112" width="70" height="40" rx="3" opacity=".42"/><rect x="160" y="108" width="80" height="8" opacity=".5"/></g>' + G +
          '<rect x="160" y="78" width="80" height="30" rx="3"/><path d="M200 78V52M115 112V52M285 112V52" /><path stroke-dasharray="5 6" opacity=".7" d="M150 124H250"/></g>' +
          '<text x="104" y="44" font-size="20" ' + T + '>S</text><text x="192" y="44" font-size="20" ' + T + '>G</text><text x="274" y="44" font-size="20" ' + T + '>D</text></svg>'
    ],
    digital: [
      // AND gate
      S + G + '<path d="M150 60H190A52 52 0 0 1 190 164H150Z"/><path d="M90 84H150M90 140H150M242 112H320"/></g>' +
          '<text x="100" y="78" font-size="16" ' + T + '>A</text><text x="100" y="134" font-size="16" ' + T + '>B</text><text x="268" y="102" font-size="16" ' + T + '>Y</text></svg>',
      // binary stream
      S + '<g ' + T + ' font-size="32" font-family="monospace"><text x="56" y="76" opacity=".95">1 0 1 1 0 0 1 0</text><text x="56" y="124" opacity=".55">0 1 0 1 1 1 0 1</text><text x="56" y="172" opacity=".3">1 1 0 0 1 0 1 1</text></g></svg>',
      // D flip-flop
      S + G + '<rect x="130" y="46" width="110" height="132" rx="6"/><path d="M80 88H130M80 148H130M240 88H300M130 140l16 8-16 8"/></g>' +
          '<text x="146" y="98" font-size="22" ' + T + '>D</text><text x="210" y="98" font-size="22" ' + T + '>Q</text><text x="86" y="140" font-size="14" ' + T + '>CLK</text></svg>'
    ]
  };

  window.NSCatalog = {
    lessons: LESSONS,
    cats: CATS,
    art: ART,
    find: function (id) { for (var i = 0; i < LESSONS.length; i++) if (LESSONS[i].id === id) return LESSONS[i]; return null; }
  };
})();
