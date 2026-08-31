/* ============================================
   GameScout Studio — Application Logic
   ============================================ */

// ---- State ----

const state = {
    currentPhase: 'design',
    design: {
        description: '',
        genre: [],
        dimension: '',
        camera: '',
        mechanics: '',
        winCondition: '',
        artStyle: '',
        palette: '',
        aestheticKeywords: '',
        referenceGames: '',
        avoidStyles: '',
        musicGenre: [],
        musicMood: [],
        sfxStyle: '',
        pipeline: 'URP',
        platform: 'PC',
        perfTarget: 'Medium',
        scope: 'Small',
        commercialUse: true
    },
    assetPlan: [],
    assetResults: {},
    gameName: ''
};

// ---- Phase Navigation ----

function goToPhase(phase) {
    state.currentPhase = phase;

    // Update sections
    document.querySelectorAll('.phase').forEach(el => el.classList.remove('active'));
    document.getElementById(`phase-${phase}`).classList.add('active');

    // Update stepper
    const phases = ['design', 'preproduction', 'assets', 'export'];
    const currentIdx = phases.indexOf(phase);
    document.querySelectorAll('.step').forEach(el => {
        const stepPhase = el.dataset.phase;
        const stepIdx = phases.indexOf(stepPhase);
        el.classList.remove('active', 'completed');
        if (stepIdx < currentIdx) el.classList.add('completed');
        if (stepIdx === currentIdx) el.classList.add('active');
    });
}

// ---- Chip/Radio Selection ----

document.addEventListener('click', function(e) {
    // Multi-select chips
    if (e.target.classList.contains('chip')) {
        e.target.classList.toggle('selected');
        updateCardStatus(e.target.closest('.design-card'));
        return;
    }

    // Single-select radio cards
    if (e.target.closest('.radio-card')) {
        const card = e.target.closest('.radio-card');
        const group = card.parentElement;
        group.querySelectorAll('.radio-card').forEach(c => c.classList.remove('selected'));
        card.classList.add('selected');
        updateCardStatus(card.closest('.design-card'));
        return;
    }

    // Style cards
    if (e.target.closest('.style-card')) {
        const card = e.target.closest('.style-card');
        const grid = card.parentElement;
        grid.querySelectorAll('.style-card').forEach(c => c.classList.remove('selected'));
        card.classList.add('selected');
        updateCardStatus(card.closest('.design-card'));
        return;
    }

    // Palette chips
    if (e.target.closest('.palette-chip')) {
        const chip = e.target.closest('.palette-chip');
        const grid = chip.parentElement;
        grid.querySelectorAll('.palette-chip').forEach(c => c.classList.remove('selected'));
        chip.classList.add('selected');
        updateCardStatus(chip.closest('.design-card'));
        return;
    }
});

// Track input changes
document.addEventListener('input', function(e) {
    if (e.target.closest('.design-card')) {
        updateCardStatus(e.target.closest('.design-card'));
    }
});

function updateCardStatus(card) {
    if (!card) return;
    const id = card.id.replace('card-', '');
    const statusEl = document.getElementById(`status-${id}`);
    if (!statusEl) return;

    const hasInput = cardHasInput(card);
    if (hasInput) {
        statusEl.textContent = 'In progress';
        statusEl.classList.add('filled');
    } else {
        statusEl.textContent = 'Not started';
        statusEl.classList.remove('filled');
    }
}

function cardHasInput(card) {
    const inputs = card.querySelectorAll('input[type="text"], textarea, select');
    for (const input of inputs) {
        if (input.value.trim()) return true;
    }
    if (card.querySelector('.chip.selected, .radio-card.selected, .style-card.selected, .palette-chip.selected')) return true;
    return false;
}

// ---- AI Decide ----

// Field name → { type, elementId/groupId, groupSelector }
const FIELD_MAP = {
    description:       { type: 'text',    id: 'game-description' },
    genre:             { type: 'chips',   group: 'genre-select' },
    dimension:         { type: 'radio',   group: 'dimension-select' },
    camera:            { type: 'radio',   group: 'camera-select' },
    mechanics:         { type: 'text',    id: 'core-mechanics' },
    winCondition:      { type: 'select',  id: 'win-condition' },
    artStyle:          { type: 'style',   group: 'artstyle-select' },
    palette:           { type: 'palette', group: 'palette-select' },
    aestheticKeywords: { type: 'text',    id: 'aesthetic-keywords' },
    referenceGames:    { type: 'text',    id: 'reference-games' },
    avoidStyles:       { type: 'text',    id: 'avoid-styles' },
    musicGenre:        { type: 'chips',   group: 'music-genre-select' },
    musicMood:         { type: 'chips',   group: 'music-mood-select' },
    sfxStyle:          { type: 'radio',   group: 'sfx-select' },
    pipeline:          { type: 'radio',   group: 'pipeline-select' },
    platform:          { type: 'radio',   group: 'platform-select' },
    perfTarget:        { type: 'radio',   group: 'perf-select' },
    scope:             { type: 'radio',   group: 'scope-select' },
};

function setFieldValue(field, value) {
    const mapping = FIELD_MAP[field];
    if (!mapping) return;

    if (mapping.type === 'text') {
        const el = document.getElementById(mapping.id);
        if (el) { el.value = value; el.dispatchEvent(new Event('input', { bubbles: true })); }

    } else if (mapping.type === 'select') {
        const el = document.getElementById(mapping.id);
        if (el) {
            // Try to match an existing option
            const opts = Array.from(el.options);
            const match = opts.find(o => o.value === value);
            if (match) { el.value = value; }
            else { el.value = value; } // will select if text matches
            el.dispatchEvent(new Event('input', { bubbles: true }));
        }

    } else if (mapping.type === 'chips') {
        const group = document.getElementById(mapping.group);
        if (!group) return;
        const values = Array.isArray(value) ? value : [value];
        // Deselect all
        group.querySelectorAll('.chip').forEach(c => c.classList.remove('selected'));
        values.forEach(v => {
            // Try to find existing chip
            const existing = Array.from(group.querySelectorAll('.chip')).find(c => c.dataset.value.toLowerCase() === v.toLowerCase());
            if (existing) {
                existing.classList.add('selected');
            } else {
                // Create custom chip
                const btn = document.createElement('button');
                btn.className = 'chip selected custom';
                btn.dataset.value = v;
                btn.textContent = v;
                group.appendChild(btn);
            }
        });
        updateCardStatus(group.closest('.design-card'));

    } else if (mapping.type === 'radio') {
        const group = document.getElementById(mapping.group);
        if (!group) return;
        const cards = group.querySelectorAll('.radio-card');
        cards.forEach(c => c.classList.remove('selected'));
        const match = Array.from(cards).find(c => c.dataset.value.toLowerCase() === value.toLowerCase());
        if (match) match.classList.add('selected');
        updateCardStatus(group.closest('.design-card'));

    } else if (mapping.type === 'style') {
        const group = document.getElementById(mapping.group);
        if (!group) return;
        group.querySelectorAll('.style-card').forEach(c => c.classList.remove('selected'));
        const match = Array.from(group.querySelectorAll('.style-card')).find(c => c.dataset.value.toLowerCase() === value.toLowerCase());
        if (match) {
            match.classList.add('selected');
        } else {
            // Create custom style card
            const btn = document.createElement('button');
            btn.className = 'style-card selected custom';
            btn.dataset.value = value;
            btn.innerHTML = `<div class="style-preview" style="background:linear-gradient(135deg, var(--accent), var(--green))"></div><span>${value}</span>`;
            group.appendChild(btn);
        }
        updateCardStatus(group.closest('.design-card'));

    } else if (mapping.type === 'palette') {
        const group = document.getElementById(mapping.group);
        if (!group) return;
        group.querySelectorAll('.palette-chip').forEach(c => c.classList.remove('selected'));
        const match = Array.from(group.querySelectorAll('.palette-chip')).find(c => c.dataset.value.toLowerCase() === value.toLowerCase());
        if (match) {
            match.classList.add('selected');
        } else {
            // Create custom palette chip
            const btn = document.createElement('button');
            btn.className = 'palette-chip selected custom';
            btn.dataset.value = value;
            btn.textContent = value;
            group.appendChild(btn);
        }
        updateCardStatus(group.closest('.design-card'));
    }
}

function setButtonLoading(btn, loading) {
    if (!btn) return;
    if (loading) {
        btn._origText = btn.textContent;
        btn.textContent = 'Thinking...';
        btn.classList.add('loading');
    } else {
        btn.textContent = btn._origText || 'Let AI Decide';
        btn.classList.remove('loading');
    }
}

async function aiDecideField(fieldName) {
    // Find the button that was clicked
    const btn = event?.target?.closest('.btn-ai-decide');
    setButtonLoading(btn, true);

    try {
        // Collect current context
        collectDesignData();
        const resp = await fetch('/api/ai-decide-field', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ field: fieldName, context: state.design })
        });
        const data = await resp.json();

        if (data.error) {
            console.error('AI error:', data.error);
            if (btn) { btn.style.borderColor = 'var(--red)'; setTimeout(() => btn.style.borderColor = '', 1500); }
            return;
        }

        setFieldValue(fieldName, data.value);
    } catch (err) {
        console.error('AI request failed:', err);
        if (btn) { btn.style.borderColor = 'var(--red)'; setTimeout(() => btn.style.borderColor = '', 1500); }
    } finally {
        setButtonLoading(btn, false);
    }
}

async function letAIDecideAll() {
    const btn = document.querySelector('.btn-ai-all');
    setButtonLoading(btn, true);

    try {
        const resp = await fetch('/api/ai-decide-all', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await resp.json();

        if (data.error) {
            console.error('AI error:', data.error);
            if (btn) { btn.style.borderColor = 'var(--red)'; setTimeout(() => btn.style.borderColor = '', 1500); }
            return;
        }

        // Apply every field from the AI response
        for (const [field, value] of Object.entries(data)) {
            if (FIELD_MAP[field]) {
                setFieldValue(field, value);
            }
        }

        // Update all card statuses
        document.querySelectorAll('.design-card').forEach(updateCardStatus);
    } catch (err) {
        console.error('AI request failed:', err);
        if (btn) { btn.style.borderColor = 'var(--red)'; setTimeout(() => btn.style.borderColor = '', 1500); }
    } finally {
        setButtonLoading(btn, false);
    }
}

// ---- Custom Input Handlers ----

function addCustomChip(groupId, inputId) {
    const input = document.getElementById(inputId);
    const group = document.getElementById(groupId);
    if (!input || !group) return;
    const value = input.value.trim();
    if (!value) return;

    // Check if already exists
    const existing = Array.from(group.querySelectorAll('.chip')).find(c => c.dataset.value.toLowerCase() === value.toLowerCase());
    if (existing) {
        existing.classList.add('selected');
    } else {
        const btn = document.createElement('button');
        btn.className = 'chip selected custom';
        btn.dataset.value = value;
        btn.textContent = value;
        group.appendChild(btn);
    }
    input.value = '';
    updateCardStatus(group.closest('.design-card'));
}

function addCustomStyle(groupId, inputId) {
    const input = document.getElementById(inputId);
    const group = document.getElementById(groupId);
    if (!input || !group) return;
    const value = input.value.trim();
    if (!value) return;

    // Deselect all existing
    group.querySelectorAll('.style-card').forEach(c => c.classList.remove('selected'));

    const btn = document.createElement('button');
    btn.className = 'style-card selected custom';
    btn.dataset.value = value;
    btn.innerHTML = `<div class="style-preview" style="background:linear-gradient(135deg, var(--accent), var(--green))"></div><span>${value}</span>`;
    group.appendChild(btn);
    input.value = '';
    updateCardStatus(group.closest('.design-card'));
}

function addCustomPalette(groupId, inputId) {
    const input = document.getElementById(inputId);
    const group = document.getElementById(groupId);
    if (!input || !group) return;
    const value = input.value.trim();
    if (!value) return;

    // Deselect all existing
    group.querySelectorAll('.palette-chip').forEach(c => c.classList.remove('selected'));

    const btn = document.createElement('button');
    btn.className = 'palette-chip selected custom';
    btn.dataset.value = value;
    btn.textContent = value;
    group.appendChild(btn);
    input.value = '';
    updateCardStatus(group.closest('.design-card'));
}

function selectChip(groupId, values) {
    const group = document.getElementById(groupId);
    if (!group) return;
    group.querySelectorAll('.chip').forEach(c => {
        if (values.includes(c.dataset.value)) {
            c.classList.add('selected');
        }
    });
}

function selectRadio(groupId, value) {
    const group = document.getElementById(groupId);
    if (!group) return;
    group.querySelectorAll('.radio-card').forEach(c => {
        c.classList.remove('selected');
        if (c.dataset.value === value) c.classList.add('selected');
    });
}

function selectStyle(groupId, value) {
    const group = document.getElementById(groupId);
    if (!group) return;
    group.querySelectorAll('.style-card').forEach(c => {
        c.classList.remove('selected');
        if (c.dataset.value === value) c.classList.add('selected');
    });
}

function selectPalette(groupId, value) {
    const group = document.getElementById(groupId);
    if (!group) return;
    group.querySelectorAll('.palette-chip').forEach(c => {
        c.classList.remove('selected');
        if (c.dataset.value === value) c.classList.add('selected');
    });
}

// ---- Collect Design Data ----

function collectDesignData() {
    const d = state.design;

    d.description = document.getElementById('game-description').value;
    d.genre = getSelectedValues('genre-select', '.chip');
    d.dimension = getSelectedValue('dimension-select', '.radio-card');
    d.camera = getSelectedValue('camera-select', '.radio-card');
    d.mechanics = document.getElementById('core-mechanics').value;
    d.winCondition = document.getElementById('win-condition').value;
    d.artStyle = getSelectedValue('artstyle-select', '.style-card');
    d.palette = getSelectedValue('palette-select', '.palette-chip');
    d.aestheticKeywords = document.getElementById('aesthetic-keywords').value;
    d.referenceGames = document.getElementById('reference-games').value;
    d.avoidStyles = document.getElementById('avoid-styles').value;
    d.musicGenre = getSelectedValues('music-genre-select', '.chip');
    d.musicMood = getSelectedValues('music-mood-select', '.chip');
    d.sfxStyle = getSelectedValue('sfx-select', '.radio-card');
    d.pipeline = getSelectedValue('pipeline-select', '.radio-card') || 'URP';
    d.platform = getSelectedValue('platform-select', '.radio-card') || 'PC';
    d.perfTarget = getSelectedValue('perf-select', '.radio-card') || 'Medium';
    d.scope = getSelectedValue('scope-select', '.radio-card') || 'Small';
    d.commercialUse = document.getElementById('commercial-use').checked;

    // Generate name from description
    state.gameName = generateGameName(d.description, d.genre, d.aestheticKeywords);
}

function getSelectedValues(groupId, selector) {
    const group = document.getElementById(groupId);
    if (!group) return [];
    return Array.from(group.querySelectorAll(`${selector}.selected`)).map(c => c.dataset.value);
}

function getSelectedValue(groupId, selector) {
    const group = document.getElementById(groupId);
    if (!group) return '';
    const sel = group.querySelector(`${selector}.selected`);
    return sel ? sel.dataset.value : '';
}

function generateGameName(desc, genres, keywords) {
    // Try to extract a thematic name from the inputs
    const words = (desc + ' ' + keywords).toLowerCase();
    const nameMap = {
        'fox': 'Skyward Fox',
        'island': 'Island Hopper',
        'crystal': 'Crystal Realms',
        'space': 'Starbound',
        'dungeon': 'Dungeon Delve',
        'forest': 'Wildwood',
        'knight': 'Blade & Crown',
        'robot': 'Circuit Break',
        'ocean': 'Deep Blue',
        'tower': 'Tower Ascent',
        'magic': 'Arcane Drift',
        'shadow': 'Shadow Step',
        'dragon': 'Dragon Rise',
    };
    for (const [key, name] of Object.entries(nameMap)) {
        if (words.includes(key)) return name;
    }
    if (genres.length > 0) {
        const genreNames = { Platformer: 'Sky Leap', RPG: 'Quest Forge', Shooter: 'Bullet Storm', Puzzle: 'Mind Shift', Racing: 'Turbo Drift', Strategy: 'War Council', Roguelike: 'Endless Descent', Sandbox: 'Open World', Simulation: 'Life Sim' };
        return genreNames[genres[0]] || 'Project Nova';
    }
    return 'Project Nova';
}

// ---- Generate GDD (Phase 2) ----

function finishDesign() {
    collectDesignData();
    buildGDD();
    generateAssetPlan();
    goToPhase('preproduction');
}

function buildGDD() {
    const d = state.design;

    // Header
    document.getElementById('gdd-header').innerHTML = `
        <h2>${state.gameName}</h2>
        <p class="gdd-tagline">${d.description || 'A new game concept'}</p>
        <div class="gdd-badges">
            ${d.genre.map(g => `<span class="gdd-badge purple">${g}</span>`).join('')}
            ${d.dimension ? `<span class="gdd-badge teal">${d.dimension}</span>` : ''}
            ${d.camera ? `<span class="gdd-badge orange">${d.camera}</span>` : ''}
            ${d.artStyle ? `<span class="gdd-badge pink">${d.artStyle}</span>` : ''}
        </div>
    `;

    // Concept
    document.getElementById('gdd-concept').innerHTML = `
        <h3>Game Concept</h3>
        ${gddItem('Genre', d.genre.join(', ') || '-')}
        ${gddItem('Dimension', d.dimension || '-')}
        ${gddItem('Camera', d.camera || '-')}
        ${gddItem('Mechanics', d.mechanics || '-')}
        ${gddItem('Win Condition', d.winCondition || '-')}
    `;

    // Visual
    document.getElementById('gdd-visual').innerHTML = `
        <h3>Visual Style</h3>
        ${gddItem('Art Style', d.artStyle || '-')}
        ${gddItem('Palette', d.palette || '-')}
        ${gddItem('Keywords', d.aestheticKeywords || '-')}
        ${gddItem('Reference Games', d.referenceGames || '-')}
        ${gddItem('Avoid', d.avoidStyles || '-')}
    `;

    // Audio
    document.getElementById('gdd-audio').innerHTML = `
        <h3>Audio Style</h3>
        ${gddItem('Music Genre', d.musicGenre.join(', ') || '-')}
        ${gddItem('Music Mood', d.musicMood.join(', ') || '-')}
        ${gddItem('SFX Style', d.sfxStyle || '-')}
    `;

    // Technical
    document.getElementById('gdd-technical').innerHTML = `
        <h3>Technical</h3>
        ${gddItem('Pipeline', d.pipeline)}
        ${gddItem('Platform', d.platform)}
        ${gddItem('Performance', d.perfTarget)}
        ${gddItem('Scope', d.scope)}
        ${gddItem('Commercial', d.commercialUse ? 'Yes' : 'No')}
    `;
}

function gddItem(key, value) {
    return `<div class="gdd-item"><span class="gdd-key">${key}</span><span class="gdd-value">${value}</span></div>`;
}

// ---- Asset Plan Generation ----

function generateAssetPlan() {
    const d = state.design;
    const is3D = d.dimension === '3D' || d.dimension === '2.5D';
    const plan = [];

    // Visual assets based on genre + game type
    if (is3D) {
        plan.push({ category: 'model', icon: '&#9726;', name: 'Player Character', query: `${d.artStyle || 'stylized'} ${getCharacterType(d)} character model`, skill: 'gamescout-3d' });
        plan.push({ category: 'model', icon: '&#9726;', name: 'Enemy / NPC', query: `${d.artStyle || 'stylized'} enemy creature ${d.aestheticKeywords || ''}`, skill: 'gamescout-3d' });
        plan.push({ category: 'model', icon: '&#9726;', name: 'Environment Props', query: `${d.artStyle || 'low-poly'} ${getEnvironmentType(d)} environment pack`, skill: 'gamescout-3d' });
        if (d.genre.includes('Platformer')) {
            plan.push({ category: 'model', icon: '&#9726;', name: 'Platform Tiles', query: `${d.artStyle || 'low-poly'} platform tiles floating islands`, skill: 'gamescout-3d' });
        }
    } else {
        plan.push({ category: 'model', icon: '&#9724;', name: 'Player Sprite', query: `${d.artStyle || 'pixel art'} player character spritesheet`, skill: 'gamescout-2d' });
        plan.push({ category: 'model', icon: '&#9724;', name: 'Enemy Sprites', query: `${d.artStyle || 'pixel art'} enemy sprites ${d.aestheticKeywords || ''}`, skill: 'gamescout-2d' });
        plan.push({ category: 'model', icon: '&#9724;', name: 'Tileset', query: `${d.artStyle || 'pixel art'} ${getEnvironmentType(d)} tileset`, skill: 'gamescout-2d' });
        plan.push({ category: 'model', icon: '&#9724;', name: 'UI Sprites', query: `${d.artStyle || 'pixel art'} game UI icons buttons`, skill: 'gamescout-2d' });
    }

    // Audio assets
    plan.push({ category: 'audio', icon: '&#127925;', name: 'Main Theme', query: `${d.musicMood.join(' ')} ${d.musicGenre.join(' ')} game theme music`, skill: 'gamescout-music' });
    plan.push({ category: 'audio', icon: '&#127925;', name: 'Menu Music', query: `calm ambient ${d.musicGenre[0] || 'orchestral'} menu theme`, skill: 'gamescout-music' });
    plan.push({ category: 'audio', icon: '&#128266;', name: 'Player SFX', query: `${d.sfxStyle || 'game'} player action sounds jump attack`, skill: 'gamescout-sfx' });
    plan.push({ category: 'audio', icon: '&#128266;', name: 'UI Sounds', query: `UI click hover confirm ${d.sfxStyle || 'clean'} game sounds`, skill: 'gamescout-sfx' });
    plan.push({ category: 'audio', icon: '&#128266;', name: 'Ambient', query: `${getEnvironmentType(d)} ambient background loop`, skill: 'gamescout-sfx' });

    // Systems / plugins
    plan.push({ category: 'system', icon: '&#128187;', name: 'Input System', query: `input system Unity ${d.dimension}`, skill: 'gamescout-github' });
    if (d.genre.includes('RPG')) {
        plan.push({ category: 'system', icon: '&#128187;', name: 'Dialogue System', query: `dialogue system Unity`, skill: 'gamescout-github' });
        plan.push({ category: 'system', icon: '&#128187;', name: 'Inventory System', query: `inventory system Unity`, skill: 'gamescout-github' });
    }
    if (d.genre.includes('Platformer')) {
        plan.push({ category: 'system', icon: '&#128187;', name: 'Character Controller', query: `${d.dimension} character controller platformer Unity`, skill: 'gamescout-github' });
    }

    // Unity Asset Store
    plan.push({ category: 'system', icon: '&#127918;', name: 'Asset Store Pack', query: `${d.artStyle || ''} ${getEnvironmentType(d)} ${d.genre[0] || 'game'} pack`, skill: 'gamescout-unity-asset-store' });

    state.assetPlan = plan;

    // Render asset requirements
    const html = `
        <h3>Asset Requirements (${plan.length} items)</h3>
        <div class="asset-req-list">
            ${plan.map(item => `
                <div class="asset-req-item">
                    <div class="asset-req-icon ${item.category}">${item.icon}</div>
                    <div>
                        <div style="font-weight:600;font-size:13px">${item.name}</div>
                        <div style="font-size:11px;color:var(--text-muted)">${item.skill}</div>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
    document.getElementById('gdd-assets').innerHTML = html;
}

function getCharacterType(d) {
    const desc = (d.description + ' ' + d.aestheticKeywords).toLowerCase();
    if (desc.includes('fox')) return 'fox';
    if (desc.includes('knight')) return 'knight';
    if (desc.includes('robot')) return 'robot';
    if (desc.includes('cat')) return 'cat';
    if (desc.includes('dragon')) return 'dragon';
    return d.genre.includes('RPG') ? 'fantasy adventurer' : 'character';
}

function getEnvironmentType(d) {
    const desc = (d.description + ' ' + d.aestheticKeywords).toLowerCase();
    if (desc.includes('forest')) return 'forest';
    if (desc.includes('space')) return 'space sci-fi';
    if (desc.includes('dungeon')) return 'dungeon';
    if (desc.includes('ocean') || desc.includes('underwater')) return 'underwater';
    if (desc.includes('city')) return 'city urban';
    if (desc.includes('desert')) return 'desert';
    if (desc.includes('island') || desc.includes('floating')) return 'fantasy floating islands';
    if (desc.includes('medieval') || desc.includes('castle')) return 'medieval castle';
    return 'fantasy environment';
}

// ---- Asset Search (Phase 3) ----

function startAssetSearch() {
    goToPhase('assets');
    const grid = document.getElementById('asset-search-grid');
    grid.innerHTML = '';

    state.assetPlan.forEach((item, idx) => {
        const cardHTML = `
            <div class="search-card" id="search-card-${idx}">
                <div class="search-card-header">
                    <div style="font-size:18px">${item.icon}</div>
                    <h3>${item.name}</h3>
                    <span class="search-card-status searching" id="search-status-${idx}">Searching...</span>
                </div>
                <div class="search-card-query">${item.skill}: "${truncate(item.query, 40)}"</div>
                <div class="search-card-body" id="search-body-${idx}">
                    <div class="search-skeleton">
                        <div class="skeleton-line"></div>
                        <div class="skeleton-line"></div>
                        <div class="skeleton-line"></div>
                    </div>
                </div>
            </div>
        `;
        grid.innerHTML += cardHTML;
    });

    // Simulate searches with staggered timing
    state.assetPlan.forEach((item, idx) => {
        const delay = 800 + Math.random() * 3000;
        setTimeout(() => {
            completeSearch(idx, item);
        }, delay);
    });

    // Show actions after all complete
    setTimeout(() => {
        document.getElementById('asset-actions').style.display = 'flex';
    }, 4500);
}

function completeSearch(idx, item) {
    const results = generateMockResults(item);
    state.assetResults[idx] = results;

    const statusEl = document.getElementById(`search-status-${idx}`);
    statusEl.textContent = results.length > 0 ? `${results.length} found` : 'No match';
    statusEl.classList.remove('searching');
    statusEl.classList.add(results.length > 0 ? 'found' : 'not-found');

    const body = document.getElementById(`search-body-${idx}`);
    if (results.length === 0) {
        body.innerHTML = `<div style="text-align:center;color:var(--text-muted);padding:20px;font-size:13px">No suitable assets found. Will use placeholder.</div>`;
        return;
    }

    body.innerHTML = results.map((r, ri) => `
        <div class="search-result-item">
            <div class="search-result-thumb">${getSourceEmoji(r.source)}</div>
            <div class="search-result-info">
                <div class="search-result-title"><a href="${r.url}" target="_blank">${r.title}</a></div>
                <div class="search-result-meta">
                    <span class="search-result-badge source">${r.source}</span>
                    <span class="search-result-badge license">${r.license}</span>
                    ${r.is_free ? '<span class="search-result-badge free">Free</span>' : ''}
                    ${ri === 0 ? '<span class="search-result-badge winner">TOP PICK</span>' : ''}
                </div>
            </div>
        </div>
    `).join('');
}

function sourceSearchUrl(source, query) {
    const q = encodeURIComponent(query || '');
    const map = {
        'Sketchfab': `https://sketchfab.com/search?q=${q}&type=models&features=downloadable`,
        'Poly Haven': 'https://polyhaven.com/models',
        'Kenney': 'https://kenney.nl/assets',
        'Freesound': `https://freesound.org/search/?q=${q}`,
        'Incompetech': 'https://incompetech.com/music/royalty-free/music.html',
        'OpenGameArt': `https://opengameart.org/art-search?keys=${q}`,
        'GitHub': `https://github.com/search?q=${q}&type=repositories`,
        'itch.io': `https://itch.io/search?q=${q}`,
        'Unity Asset Store': `https://assetstore.unity.com/search#q=${q}`,
    };
    return map[source] || `https://duckduckgo.com/?q=${q}`;
}

function getSourceEmoji(source) {
    const map = {
        'Sketchfab': '&#128225;',
        'Poly Haven': '&#127760;',
        'Kenney': '&#127922;',
        'Freesound': '&#128266;',
        'Incompetech': '&#127925;',
        'OpenGameArt': '&#127912;',
        'GitHub': '&#128187;',
        'itch.io': '&#127918;',
        'Unity Asset Store': '&#9883;',
    };
    return map[source] || '&#128194;';
}

function generateMockResults(item) {
    // Generate contextual mock results based on skill type
    const skillResults = {
        'gamescout-3d': [
            { title: 'Low Poly Nature Pack', source: 'Poly Haven', license: 'CC0', is_free: true, url: '#' },
            { title: 'Stylized Character Kit', source: 'Sketchfab', license: 'CC-BY', is_free: true, url: '#' },
            { title: 'Fantasy Props Bundle', source: 'Kenney', license: 'CC0', is_free: true, url: '#' },
        ],
        'gamescout-2d': [
            { title: 'Pixel Adventure Pack', source: 'itch.io', license: 'CC0', is_free: true, url: '#' },
            { title: 'RPG Sprite Collection', source: 'OpenGameArt', license: 'CC-BY', is_free: true, url: '#' },
            { title: 'UI Asset Kit', source: 'Kenney', license: 'CC0', is_free: true, url: '#' },
        ],
        'gamescout-music': [
            { title: 'Adventure Overture', source: 'Incompetech', license: 'Royalty-Free', is_free: true, url: '#' },
            { title: 'Mystic Forest Theme', source: 'Incompetech', license: 'Royalty-Free', is_free: true, url: '#' },
        ],
        'gamescout-sfx': [
            { title: 'Action Sound Pack', source: 'Freesound', license: 'CC0', is_free: true, url: '#' },
            { title: 'Game UI Sounds', source: 'OpenGameArt', license: 'CC0', is_free: true, url: '#' },
            { title: 'Ambient Nature Loop', source: 'Freesound', license: 'CC-BY', is_free: true, url: '#' },
        ],
        'gamescout-github': [
            { title: 'Unity Open Project', source: 'GitHub', license: 'MIT', is_free: true, url: '#' },
            { title: 'Platformer Controller 2D/3D', source: 'GitHub', license: 'MIT', is_free: true, url: '#' },
        ],
        'gamescout-unity-asset-store': [
            { title: 'Fantasy Environment Pack', source: 'Unity Asset Store', license: 'Asset Store EULA', is_free: true, url: '#' },
            { title: 'Stylized Character Starter', source: 'Unity Asset Store', license: 'Asset Store EULA', is_free: true, url: '#' },
        ],
    };

    const base = skillResults[item.skill] || [{ title: 'Generic Asset', source: 'Web', license: 'CC0', is_free: true, url: '#' }];

    // Customize titles based on query context; resolve '#' placeholders to a
    // real search URL on the result's source site for this item's query
    return base.map(r => ({
        ...r,
        title: customizeTitle(r.title, item),
        url: (r.url && r.url !== '#') ? r.url : sourceSearchUrl(r.source, item.query || item.name),
    }));
}

function customizeTitle(title, item) {
    // Add contextual flavor to titles based on the item name/query
    const nameWords = item.name.toLowerCase();
    if (nameWords.includes('player')) return title.replace('Generic', 'Player');
    if (nameWords.includes('enemy')) return title.replace('Character', 'Enemy');
    if (nameWords.includes('main theme')) return title.replace('Sound Pack', 'Main Theme');
    if (nameWords.includes('menu')) return title.replace('Overture', 'Calm Menu Theme');
    if (nameWords.includes('ambient')) return title.replace('Action', 'Ambient');
    return title;
}

// ---- Export (Phase 4) ----

function switchExportTab(tab) {
    document.querySelectorAll('.export-tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`.export-tab[onclick="switchExportTab('${tab}')"]`).classList.add('active');

    const output = document.getElementById('export-output');
    switch (tab) {
        case 'yaml':
            output.textContent = generateYAML();
            break;
        case 'gdd':
            output.textContent = generateGDDMarkdown();
            break;
        case 'assets':
            output.textContent = generateAssetPlanMarkdown();
            break;
        case 'prompt':
            output.textContent = generateClaudePrompt();
            break;
    }
}

function generateYAML() {
    const d = state.design;
    const polyMap = { 'Low': 5000, 'Medium': 15000, 'High': 50000 };
    return `version: "1.0"

game:
  name: "${state.gameName}"
  genre: [${d.genre.map(g => `"${g}"`).join(', ')}]
  engine: "Unity"
  engine_version: "2022.3"

art_style:
  visual_style: "${d.artStyle || 'stylized-3d'}"
  color_palette: [${(d.palette ? [d.palette] : []).map(p => `"${p}"`).join(', ')}]
  aesthetic_keywords: [${d.aestheticKeywords.split(',').map(k => `"${k.trim()}"`).filter(k => k !== '""').join(', ')}]
  reference_games: [${d.referenceGames.split(',').map(g => `"${g.trim()}"`).filter(g => g !== '""').join(', ')}]
  avoid_styles: [${d.avoidStyles.split(',').map(s => `"${s.trim()}"`).filter(s => s !== '""').join(', ')}]

audio_style:
  music_genre: [${d.musicGenre.map(g => `"${g}"`).join(', ')}]
  mood: [${d.musicMood.map(m => `"${m}"`).join(', ')}]
  sfx_style: "${d.sfxStyle || 'cartoony'}"

technical_requirements:
  max_poly_count: ${polyMap[d.perfTarget] || 15000}
  preferred_3d_formats: ["FBX", "GLTF"]
  unity_render_pipeline: "${d.pipeline}"

licensing:
  allowed_licenses: [${d.commercialUse ? '"CC0", "CC-BY", "MIT"' : '"CC0", "CC-BY", "CC-BY-SA", "CC-BY-NC", "MIT"'}]
  require_commercial_use: ${d.commercialUse}`;
}

function generateGDDMarkdown() {
    const d = state.design;
    return `# ${state.gameName} \u2014 Game Design Document

## Overview
- **Genre**: ${d.genre.join(', ') || 'TBD'}
- **Perspective**: ${d.camera || 'TBD'}
- **Dimension**: ${d.dimension || 'TBD'}
- **Art Style**: ${d.artStyle || 'TBD'}
- **Target Platform**: ${d.platform || 'PC'}
- **Scope**: ${d.scope || 'Small'}
- **Render Pipeline**: ${d.pipeline || 'URP'}

## Game Concept
${d.description || 'No description provided.'}

## Core Mechanics
${d.mechanics ? d.mechanics.split(',').map(m => `- ${m.trim()}`).join('\n') : '- TBD'}

## Win/Lose Condition
${d.winCondition || 'TBD'}

## Visual Style
- **Art Style**: ${d.artStyle || 'TBD'}
- **Color Palette**: ${d.palette || 'TBD'}
- **Aesthetic**: ${d.aestheticKeywords || 'TBD'}
- **Reference Games**: ${d.referenceGames || 'None'}
- **Avoid**: ${d.avoidStyles || 'None'}

## Audio
- **Music Genre**: ${d.musicGenre.join(', ') || 'TBD'}
- **Music Mood**: ${d.musicMood.join(', ') || 'TBD'}
- **SFX Style**: ${d.sfxStyle || 'TBD'}

## Asset Requirements

### Visual Assets
${state.assetPlan.filter(a => a.category === 'model').map(a => `- ${a.name}: "${a.query}"`).join('\n')}

### Audio Assets
${state.assetPlan.filter(a => a.category === 'audio').map(a => `- ${a.name}: "${a.query}"`).join('\n')}

### Systems / Plugins
${state.assetPlan.filter(a => a.category === 'system').map(a => `- ${a.name}: "${a.query}"`).join('\n')}

## UI Screens
- Main Menu: Play, Settings, Quit
- HUD: Score, Health, Timer (as applicable)
- Pause Menu: Resume, Settings, Quit to Menu
- Game Over: Score, Retry, Main Menu

## Technical Notes
- Render pipeline: ${d.pipeline || 'URP'}
- Max poly count: ${d.perfTarget === 'Low' ? '<5K' : d.perfTarget === 'High' ? '15-50K' : '5-15K'} tris per object
- Camera: ${d.camera || 'Third-person'}
`;
}

function generateAssetPlanMarkdown() {
    const groups = { model: 'Visual Assets', audio: 'Audio Assets', system: 'Systems / Plugins' };
    let md = `# Asset Plan \u2014 ${state.gameName}\n\nGenerated from GDD on ${new Date().toISOString().split('T')[0]}.\n\n`;

    for (const [cat, title] of Object.entries(groups)) {
        const items = state.assetPlan.filter(a => a.category === cat);
        if (items.length === 0) continue;
        md += `## ${title}\n`;
        items.forEach((item, idx) => {
            const results = state.assetResults[state.assetPlan.indexOf(item)];
            if (results && results.length > 0) {
                md += `- [x] ${item.name} \u2014 **"${results[0].title}"** from ${results[0].source} (${results[0].license})\n`;
                if (results.length > 1) {
                    md += `      Alt: "${results[1].title}" from ${results[1].source}\n`;
                }
            } else {
                md += `- [ ] ${item.name} \u2014 "${item.query}" (needs search)\n`;
            }
        });
        md += '\n';
    }
    return md;
}

function generateClaudePrompt() {
    const d = state.design;
    return `I want to make a game using Unity. Here's my game design:

**${state.gameName}** \u2014 ${d.description || 'A new game'}

Genre: ${d.genre.join(', ')}
Dimension: ${d.dimension}
Camera: ${d.camera}
Art Style: ${d.artStyle}
Render Pipeline: ${d.pipeline}

Please use the make-game skill to build this. The .gamescout.yaml and GDD.md are ready. Start with Phase 2 (preproduction) \u2014 search for all the assets listed in the GDD using the gamescout skills in parallel, then proceed to Phase 3 (development) with unity-dev.

Key requirements:
- ${d.commercialUse ? 'All assets must allow commercial use' : 'Any free license is fine'}
- Target poly count: ${d.perfTarget === 'Low' ? '<5K' : d.perfTarget === 'High' ? '15-50K' : '5-15K'} tris
- Scope: ${d.scope} (${d.scope === 'Minimal' ? '1 scene' : d.scope === 'Small' ? '2-3 scenes' : '5+ scenes'})
- Music style: ${d.musicGenre.join(', ')} / ${d.musicMood.join(', ')}
- SFX style: ${d.sfxStyle}

Let's go!`;
}

function copyExport() {
    const text = document.getElementById('export-output').textContent;
    navigator.clipboard.writeText(text).then(() => {
        const btn = document.querySelector('.btn-copy');
        btn.textContent = 'Copied!';
        setTimeout(() => btn.textContent = 'Copy to Clipboard', 2000);
    });
}

// ---- Reset ----

function resetAll() {
    // Clear all inputs
    document.querySelectorAll('input[type="text"], textarea').forEach(el => el.value = '');
    document.querySelectorAll('select').forEach(el => el.selectedIndex = 0);
    document.querySelectorAll('.chip.selected, .radio-card.selected, .style-card.selected, .palette-chip.selected').forEach(el => el.classList.remove('selected'));

    // Re-select defaults
    selectRadio('pipeline-select', 'URP');
    selectRadio('platform-select', 'PC');
    selectRadio('perf-select', 'Medium');
    selectRadio('scope-select', 'Small');
    document.getElementById('commercial-use').checked = true;

    // Reset status badges
    document.querySelectorAll('.card-status').forEach(el => {
        el.textContent = 'Not started';
        el.classList.remove('filled');
    });

    // Reset state
    state.assetPlan = [];
    state.assetResults = {};
    state.gameName = '';

    goToPhase('design');
}

// ---- Utilities ----

function truncate(str, max) {
    return str.length > max ? str.slice(0, max) + '...' : str;
}

// ---- Init ----

// Set up export tab default content
goToPhase('design');

// When entering export phase, generate content
const observer = new MutationObserver(() => {
    if (document.getElementById('phase-export').classList.contains('active')) {
        switchExportTab('yaml');
    }
});
observer.observe(document.getElementById('phase-export'), { attributes: true, attributeFilter: ['class'] });
