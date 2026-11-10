// Add videos here with a unique id, course id, video source, and optional thumbnail.
window.VIDEOS = [
    { id: "circuit-theory-1", title: "Circuit Analysis Made Easy", course: "circuit-theory", src: "videos/circuit_theory/circuit-theory-1.mp4", thumbnail: "videos/thumbnails/circuit-theory-1.jpg", duration: 248, desc: "Learn how to solve complex circuits step-by-step using simple methods.", icon: "analytics", art: 0, lesson: "04" },
    { id: "digital-electronics-analog-to-digital-math", title: "Analog to Digital Math", course: "digital-electronics", src: "videos/digital_electronics/Analog_to_Digital_Math.mp4", thumbnail: "videos/thumbnails/digital-electronics-analog-to-digital-math.jpg", duration: 557, desc: "Follow the maths behind converting analogue signals into digital samples.", icon: "graphic_eq", art: 0, lesson: "01" },
    { id: "digital-electronics-beyond-the-binary", title: "Beyond the Binary", course: "digital-electronics", src: "videos/digital_electronics/Beyond_the_Binary.mp4", thumbnail: "videos/thumbnails/digital-electronics-beyond-the-binary.jpg", duration: 561, desc: "Explore how digital systems represent information beyond simple binary values.", icon: "data_object", art: 1, lesson: "02" },
    { id: "digital-electronics-complements-binary-math", title: "Complements and Binary Math", course: "digital-electronics", src: "videos/digital_electronics/Complements___Binary_Math.mp4", thumbnail: "videos/thumbnails/digital-electronics-complements-binary-math.jpg", duration: 556, desc: "Learn how complements represent values and simplify binary arithmetic.", icon: "calculate", art: 2, lesson: "03" },
    { id: "digital-electronics-data-and-number-systems", title: "Data and Number Systems", course: "digital-electronics", src: "videos/digital_electronics/Data_and_Number_Systems.mp4", thumbnail: "videos/thumbnails/digital-electronics-data-and-number-systems.jpg", duration: 434, desc: "Understand how number systems encode numeric data in digital devices.", icon: "pin", art: 0, lesson: "04" },
    { id: "digital-electronics-decoding-alphanumeric-codes", title: "Decoding Alphanumeric Codes", course: "digital-electronics", src: "videos/digital_electronics/Decoding_Alphanumeric_Codes.mp4", thumbnail: "videos/thumbnails/digital-electronics-decoding-alphanumeric-codes.jpg", duration: 470, desc: "See how digital codes encode letters, numbers, and symbols.", icon: "text_fields", art: 1, lesson: "05" },
    { id: "digital-electronics-decoding-digital-numbers", title: "Decoding Digital Numbers", course: "digital-electronics", src: "videos/digital_electronics/Decoding_Digital_Numbers.mp4", thumbnail: "videos/thumbnails/digital-electronics-decoding-digital-numbers.jpg", duration: 440, desc: "Learn how encoded bit patterns are interpreted as numeric values.", icon: "tag", art: 2, lesson: "06" },
    { id: "digital-electronics-digital-logic-basics", title: "Digital Logic Basics", course: "digital-electronics", src: "videos/digital_electronics/Digital_Logic_Basics.mp4", thumbnail: "videos/thumbnails/digital-electronics-digital-logic-basics.jpg", duration: 516, desc: "Explore logic gates, truth tables, and foundational digital circuits.", icon: "toggle_on", art: 0, lesson: "07" },
    { id: "digital-electronics-error-detection-codes", title: "Error-Detection Codes", course: "digital-electronics", src: "videos/digital_electronics/Error-Detection_Codes.mp4", thumbnail: "videos/thumbnails/digital-electronics-error-detection-codes.jpg", duration: 483, desc: "Learn how extra bits help detect errors in transmitted or stored data.", icon: "verified", art: 1, lesson: "08" },
    { id: "digital-electronics-how-computers-subtract-by-adding", title: "How Computers Subtract by Adding", course: "digital-electronics", src: "videos/digital_electronics/How_Computers_Subtract_By_Adding.mp4", thumbnail: "videos/thumbnails/digital-electronics-how-computers-subtract-by-adding.jpg", duration: 84, desc: "Understand how binary complements let computers perform subtraction through addition.", icon: "exposure", art: 2, lesson: "09" },
    { id: "digital-electronics-programmable-logic-arrays", title: "How Programmable Logic Arrays Work", course: "digital-electronics", src: "videos/digital_electronics/How_Programmable_Logic_Arrays_Work.mp4", thumbnail: "videos/thumbnails/digital-electronics-programmable-logic-arrays.jpg", duration: 77, desc: "See how programmable logic arrays implement combinational logic.", icon: "schema", art: 0, lesson: "10" },
    { id: "digital-electronics-counters-and-circuit-glitches", title: "Inside Digital Counters and Circuit Glitches", course: "digital-electronics", src: "videos/digital_electronics/Inside_Digital_Counters_and_Circuit_Glitches.mp4", thumbnail: "videos/thumbnails/digital-electronics-counters-and-circuit-glitches.jpg", duration: 90, desc: "Learn how digital counters work and why circuit transitions can cause glitches.", icon: "memory", art: 1, lesson: "11" },
    { id: "digital-electronics-number-systems-binary-math", title: "Number Systems and Binary Math", course: "digital-electronics", src: "videos/digital_electronics/Number_Systems___Binary_Math.mp4", thumbnail: "videos/thumbnails/digital-electronics-number-systems-binary-math.jpg", duration: 528, desc: "Learn how number systems connect to binary arithmetic.", icon: "functions", art: 2, lesson: "12" },
    { id: "digital-electronics-hamming-code-mystery", title: "The Hamming Code Mystery", course: "digital-electronics", src: "videos/digital_electronics/The_Hamming_Code_Mystery.mp4", thumbnail: "videos/thumbnails/digital-electronics-hamming-code-mystery.jpg", duration: 459, desc: "Explore how Hamming codes locate and correct bit errors.", icon: "rule", art: 0, lesson: "13" },
    { id: "digital-electronics-boolean-algebra", title: "Boolean Algebra", course: "digital-electronics", src: "videos/digital_electronics/Boolean_Algebra.mp4", thumbnail: "videos/thumbnails/digital-electronics-boolean-algebra.jpg", duration: 443, desc: "Simplify Boolean expressions and see how algebra makes logic circuits more efficient.", icon: "functions", art: 1, lesson: "14" },
    { id: "digital-electronics-combinational-logic", title: "Combinational Logic", course: "digital-electronics", src: "videos/digital_electronics/Combinational_Logic.mp4", thumbnail: "videos/thumbnails/digital-electronics-combinational-logic.jpg", duration: 517, desc: "Learn how logic gates combine to produce outputs from their current inputs.", icon: "account_tree", art: 2, lesson: "15" },
    { id: "digital-electronics-digital-translator", title: "The Digital Translator", course: "digital-electronics", src: "videos/digital_electronics/The_Digital_Translator.mp4", thumbnail: "videos/thumbnails/digital-electronics-digital-translator.jpg", duration: 450, desc: "Discover how digital systems translate information between codes and formats.", icon: "translate", art: 0, lesson: "16" },
    { id: "digital-electronics-canonical-forms", title: "Canonical Forms", course: "digital-electronics", src: "videos/digital_electronics/Canonical_Forms.mp4", thumbnail: "videos/thumbnails/digital-electronics-canonical-forms.jpg", duration: 473, desc: "Explore canonical Boolean forms and how they represent logic functions.", icon: "schema", art: 1, lesson: "17" },
    { id: "digital-electronics-clocked-sr-flip-flops", title: "Basic Clocked SR Flip-Flops", course: "digital-electronics", src: "videos/digital_electronics/Basic___Clocked_SR_Flip-Flops.mp4", thumbnail: "videos/thumbnails/digital-electronics-clocked-sr-flip-flops.jpg", duration: 449, desc: "Learn how clocked SR flip-flops store a bit and respond to set and reset inputs.", icon: "flip", art: 2, lesson: "18" },
    { id: "digital-electronics-building-digital-memory", title: "Building Digital Memory", course: "digital-electronics", src: "videos/digital_electronics/Building_Digital_Memory.mp4", thumbnail: "videos/thumbnails/digital-electronics-building-digital-memory.jpg", duration: 506, desc: "See how digital memory is built from circuits that store binary information.", icon: "memory", art: 0, lesson: "19" },
    { id: "digital-electronics-decoders-and-encoders", title: "Decoders and Encoders", course: "digital-electronics", src: "videos/digital_electronics/Decoders_and_Encoders.mp4", thumbnail: "videos/thumbnails/digital-electronics-decoders-and-encoders.jpg", duration: 516, desc: "Understand how decoders and encoders translate between digital input and output patterns.", icon: "sync_alt", art: 1, lesson: "20" },
    { id: "digital-electronics-logic-gates", title: "Digital Logic Gates", course: "digital-electronics", src: "videos/digital_electronics/Digital_Logic_Gates.mp4", thumbnail: "videos/thumbnails/digital-electronics-logic-gates.jpg", duration: 518, desc: "Explore the logic gates that form the building blocks of digital circuits.", icon: "toggle_on", art: 2, lesson: "21" },
    { id: "digital-electronics-logic-upgrades", title: "Digital Logic Upgrades", course: "digital-electronics", src: "videos/digital_electronics/Digital_Logic_Upgrades.mp4", thumbnail: "videos/thumbnails/digital-electronics-logic-upgrades.jpg", duration: 499, desc: "Learn how digital logic circuits can be improved and combined into more capable designs.", icon: "upgrade", art: 0, lesson: "22" },
    { id: "digital-electronics-magnitude-comparators", title: "Magnitude Comparators", course: "digital-electronics", src: "videos/digital_electronics/Magnitude_Comparators.mp4", thumbnail: "videos/thumbnails/digital-electronics-magnitude-comparators.jpg", duration: 397, desc: "See how digital circuits compare two binary values to determine which is greater.", icon: "compare_arrows", art: 1, lesson: "23" },
    { id: "digital-electronics-mux-demux", title: "MUX and DEMUX Explained", course: "digital-electronics", src: "videos/digital_electronics/MUX___DEMUX_Explained.mp4", thumbnail: "videos/thumbnails/digital-electronics-mux-demux.jpg", duration: 536, desc: "Understand how multiplexers and demultiplexers route digital signals.", icon: "call_split", art: 2, lesson: "24" },
    { id: "digital-electronics-universal-gates", title: "Universal Gates", course: "digital-electronics", src: "videos/digital_electronics/Universal_Gates.mp4", thumbnail: "videos/thumbnails/digital-electronics-universal-gates.jpg", duration: 439, desc: "Learn why NAND and NOR gates can be used to build any digital logic function.", icon: "all_inclusive", art: 0, lesson: "25" },
    { id: "physical-electronics-architecture-of-solids", title: "Architecture of Solids", course: "physical-electronics", src: "videos/physical_electronics/Architecture_of_Solids.mp4", thumbnail: "videos/thumbnails/physical-electronics-architecture-of-solids.jpg", duration: 506, desc: "Explore how the structure of solids shapes their electrical properties.", icon: "view_in_ar", art: 0, lesson: "01" },
    { id: "physical-electronics-bohr-atomic-model", title: "Bohr's Atomic Model", course: "physical-electronics", src: "videos/physical_electronics/Bohr_s_Atomic_Model.mp4", thumbnail: "videos/thumbnails/physical-electronics-bohr-atomic-model.jpg", duration: 377, desc: "Understand Bohr's model of the atom and its electron energy levels.", icon: "blur_circular", art: 1, lesson: "02" },
    { id: "physical-electronics-classification-of-solids", title: "Classification of Solids", course: "physical-electronics", src: "videos/physical_electronics/Classification_of_Solids.mp4", thumbnail: "videos/thumbnails/physical-electronics-classification-of-solids.jpg", duration: 405, desc: "Compare conductors, semiconductors, and insulators by their material properties.", icon: "category", art: 2, lesson: "03" },
    { id: "digital-electronics-memory-building-blocks", title: "Memory Building Blocks", course: "digital-electronics", src: "videos/digital_electronics/Memory_Building_Blocks.mp4", thumbnail: "videos/thumbnails/digital-electronics-memory-building-blocks.jpg", duration: 550, desc: "Explore the basic circuits and components used to build digital memory.", icon: "memory", art: 2, lesson: "26" },
    { id: "physical-electronics-silicon-showdown", title: "The Silicon Showdown", course: "physical-electronics", src: "videos/physical_electronics/The_Silicon_Showdown.mp4", thumbnail: "videos/thumbnails/physical-electronics-silicon-showdown.jpg", duration: 514, desc: "Discover why silicon became the defining material for modern electronics.", icon: "memory", art: 1, lesson: "04" },
    { id: "circuit-theory-basic-laws-topology-kcl", title: "Basic Laws, Topology, and KCL", course: "circuit-theory", src: "videos/circuit_theory/Basic Laws, Topology, KCL.mp4", thumbnail: "videos/thumbnails/circuit-theory-basic-laws-topology-kcl.jpg", duration: 382, desc: "Review fundamental circuit laws, network topology, and Kirchhoff's Current Law.", icon: "account_tree", art: 0, lesson: "01" },
    { id: "circuit-theory-circuit-theorems", title: "Circuit Theorems", course: "circuit-theory", src: "videos/circuit_theory/Circuit_Theorems.mp4", thumbnail: "videos/thumbnails/circuit-theory-circuit-theorems.jpg", duration: 503, desc: "Explore the core theorems used to simplify and solve electrical circuits.", icon: "schema", art: 1, lesson: "02" },
    { id: "circuit-theory-fundamentals-of-circuits", title: "Fundamentals of Circuits", course: "circuit-theory", src: "videos/circuit_theory/Fundamentals_of_Circuits.mp4", thumbnail: "videos/thumbnails/circuit-theory-fundamentals-of-circuits.jpg", duration: 530, desc: "Build a foundation in circuit variables, elements, and basic analysis.", icon: "electric_bolt", art: 2, lesson: "03" },
    { id: "circuit-theory-network-topology-energy-storage", title: "Network Topology, Energy Storage, and Op-Amps", course: "circuit-theory", src: "videos/circuit_theory/Network Topology, Energy Storage, First and Second Order Circuits, Operational Amplifiers.mp4", thumbnail: "videos/thumbnails/circuit-theory-network-topology-energy-storage.jpg", duration: 384, desc: "Connect network topology and energy-storage circuits to first- and second-order responses and operational amplifiers.", icon: "device_hub", art: 0, lesson: "04" },
    { id: "circuit-theory-passive-active-elements-analysis", title: "Circuit Elements, Analysis, and Electronics Careers", course: "circuit-theory", src: "videos/circuit_theory/Passive Elements, Active Elements, Time and Frequency Analysis, Careers in Electronics.mp4", thumbnail: "videos/thumbnails/circuit-theory-passive-active-elements.jpg", duration: 488, desc: "Compare passive and active elements, explore time- and frequency-domain analysis, and learn about careers in electronics.", icon: "tune", art: 1, lesson: "05" }
];

(function () {
    const storageKey = "notespark-generated-videos-v1";

    function readGeneratedVideos() {
        try {
            const items = JSON.parse(localStorage.getItem(storageKey) || "[]");
            return Array.isArray(items) ? items.filter(item =>
                item && typeof item.id === "string" &&
                typeof item.title === "string" &&
                typeof item.src === "string"
            ) : [];
        } catch (error) {
            console.error("Unable to read generated videos:", error);
            return [];
        }
    }

    const apiHost = window.NOTESPARK_API_BASE_URL
        ? new URL(window.NOTESPARK_API_BASE_URL).hostname
        : "localhost";
    const isHosted = !["localhost", "127.0.0.1", "::1"].includes(apiHost);
    const generatedVideos = isHosted ? [] : readGeneratedVideos();
    window.VIDEOS.push(...generatedVideos);

    window.NSGeneratedVideos = {
        list: function () {
            return readGeneratedVideos();
        },
        add: function (item) {
            if (!item || typeof item.id !== "string" ||
                typeof item.title !== "string" || typeof item.src !== "string") {
                throw new Error("Generated video details are invalid.");
            }

            const items = readGeneratedVideos().filter(video => video.id !== item.id);
            items.push(item);
            try {
                localStorage.setItem(storageKey, JSON.stringify(items));
            } catch (error) {
                console.error("Unable to save generated video:", error);
                throw new Error("The generated video could not be saved for the watch page.");
            }

            const existingIndex = window.VIDEOS.findIndex(video => video.id === item.id);
            if (existingIndex >= 0) window.VIDEOS[existingIndex] = item;
            else window.VIDEOS.push(item);
        },
        remove: function (id) {
            const items = readGeneratedVideos().filter(video => video.id !== id);
            try {
                localStorage.setItem(storageKey, JSON.stringify(items));
            } catch (error) {
                console.error("Unable to remove generated video:", error);
                throw new Error("The generated video could not be removed from this browser.");
            }

            window.VIDEOS = window.VIDEOS.filter(video => video.id !== id);
        }
    };
})();
