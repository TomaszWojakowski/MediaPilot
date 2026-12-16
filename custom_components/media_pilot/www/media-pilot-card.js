/* MediaPilot Lovelace card — shared catalog, selectable player. */
const CARD_VERSION = "0.1.0-beta.3";

class MediaPilotCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity) throw new Error("Please define a MediaPilot catalog entity");
    this.config = { title: "MediaPilot", ...config };
    this._filter = "";
    this._edit = false;
    this._dragId = null;
    this._selectedPlayer = config.default_player || config.player || null;
    this.render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this.isConnected) this.render();
  }

  connectedCallback() { this.render(); }
  getCardSize() { return 6; }

  _call(service, data = {}) {
    return this._hass.callService("media_pilot", service, data);
  }

  _playerEntities() {
    return Object.values(this._hass.states)
      .filter(state => state.entity_id.startsWith("media_player."))
      .sort((a, b) => (a.attributes.friendly_name || a.entity_id)
        .localeCompare(b.attributes.friendly_name || b.entity_id));
  }

  _playerId() {
    const players = this._playerEntities();
    if (players.some(player => player.entity_id === this._selectedPlayer)) {
      return this._selectedPlayer;
    }
    const configured = this.config.default_player || this.config.player;
    if (players.some(player => player.entity_id === configured)) {
      this._selectedPlayer = configured;
    } else {
      this._selectedPlayer = players[0]?.entity_id || null;
    }
    return this._selectedPlayer;
  }

  _esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[c]);
  }

  _sourceMarkup(source, prefs, currentId) {
    const pinned = (prefs.pinned || []).includes(source.source_id);
    const hidden = (prefs.hidden || []).includes(source.source_id);
    const playing = source.source_id === currentId;
    return `
      <div class="source ${playing ? "playing" : ""} ${hidden ? "hidden" : ""}"
           data-id="${this._esc(source.source_id)}" draggable="${this._edit}">
        <div class="source-main">
          ${source.image ? `<img src="${this._esc(source.image)}" alt="" loading="lazy">` : '<div class="cover">♫</div>'}
          <div class="source-text">
            <div class="source-name">${this._esc(source.name)}</div>
            <div class="source-meta">${this._esc(source.media_type)}</div>
          </div>
          ${playing ? '<span class="playing-mark">▶</span>' : ""}
        </div>
        <div class="source-actions">
          <button data-action="pin" title="Pin source" aria-label="Pin source">${pinned ? "★" : "☆"}</button>
          <button data-action="hide" title="${hidden ? "Show" : "Hide"} source" aria-label="Toggle visibility">${hidden ? "◉" : "⊘"}</button>
        </div>
      </div>`;
  }

  render() {
    if (!this._hass || !this.config) return;
    const entity = this._hass.states[this.config.entity];
    const attrs = entity?.attributes || {};
    const sources = attrs.sources || [];
    const prefs = attrs.preferences || { order: [], pinned: [], hidden: [] };
    const playerId = this._playerId();
    const player = playerId ? this._hass.states[playerId] : null;
    const playerAttrs = player?.attributes || {};
    const playback = {
      state: player?.state || "unavailable",
      title: playerAttrs.media_title,
      artist: playerAttrs.media_artist,
      image: playerAttrs.entity_picture,
      content_id: playerAttrs.media_content_id,
    };
    const query = this._filter.toLocaleLowerCase();
    const order = prefs.order || [];
    const byId = new Map(sources.map(source => [source.source_id, source]));
    const ordered = order.map(id => byId.get(id)).filter(Boolean);
    for (const source of sources) {
      if (!ordered.some(item => item.source_id === source.source_id)) ordered.push(source);
    }
    const pinnedIds = new Set(prefs.pinned || []);
    ordered.sort((a, b) => Number(pinnedIds.has(b.source_id)) - Number(pinnedIds.has(a.source_id)));
    const visible = ordered.filter(source =>
      (this._edit || !(prefs.hidden || []).includes(source.source_id)) &&
      (source.name || "").toLocaleLowerCase().includes(query)
    );
    const current = sources.find(source => source.provider_id === playback.content_id);
    const currentId = current?.source_id;
    const players = this._playerEntities();

    this.innerHTML = `
      <ha-card>
        <div class="header">
          <div><div class="title">${this._esc(this.config.title)}</div>
          <div class="subtitle">${sources.length} shared sources</div></div>
          <button class="edit" id="edit">${this._edit ? "Done" : "Organize"}</button>
        </div>
        <div class="player-picker">
          <label for="player">PLAYER</label>
          <select id="player" ${players.length ? "" : "disabled"}>
            ${players.map(item => `<option value="${this._esc(item.entity_id)}" ${item.entity_id === playerId ? "selected" : ""}>${this._esc(item.attributes.friendly_name || item.entity_id)}</option>`).join("")}
          </select>
        </div>
        <div class="now">
          ${playback.image ? `<img src="${this._esc(playback.image)}" alt="">` : '<div class="now-cover">♫</div>'}
          <div class="now-text">
            <div class="now-label">NOW PLAYING · ${this._esc(playback.state)}</div>
            <div class="now-title">${this._esc(playback.title || current?.name || "Nothing playing")}</div>
            <div class="now-artist">${this._esc(playback.artist || playerId || "No media player selected")}</div>
          </div>
        </div>
        <div class="controls">
          <button id="previous" title="Previous" ${playerId ? "" : "disabled"}>⏮</button>
          <button id="stop" title="Stop" ${playerId ? "" : "disabled"}>■</button>
          <button id="next" title="Next" ${playerId ? "" : "disabled"}>⏭</button>
          <button id="refresh" title="Refresh">↻</button>
        </div>
        <div class="search"><input id="search" type="search" placeholder="Search sources…" value="${this._esc(this._filter)}"></div>
        <div class="sources">${visible.length ? visible.map(source => this._sourceMarkup(source, prefs, currentId)).join("") : '<div class="empty">No matching sources</div>'}</div>
      </ha-card>
      <style>
        ha-card{overflow:hidden;color:var(--primary-text-color)}
        .header{display:flex;justify-content:space-between;align-items:center;padding:16px 16px 10px}
        .title{font-size:20px;font-weight:600}.subtitle,.source-meta,.now-artist{font-size:12px;color:var(--secondary-text-color);margin-top:3px}
        button{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:0;border-radius:8px;padding:8px 11px;cursor:pointer}
        button:disabled{opacity:.35;cursor:not-allowed}.edit{font-size:13px}
        .player-picker{padding:4px 16px 12px}.player-picker label{display:block;font-size:10px;letter-spacing:.08em;color:var(--secondary-text-color);margin-bottom:5px}
        .player-picker select{box-sizing:border-box;width:100%;padding:10px 12px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit}
        .now{display:flex;gap:12px;align-items:center;padding:12px 16px}
        .now img,.now-cover{width:64px;height:64px;object-fit:cover;border-radius:8px}.now-cover,.cover{display:grid;place-items:center;background:var(--secondary-background-color);font-size:25px}
        .now-text{min-width:0}.now-label{font-size:10px;letter-spacing:.08em;color:var(--secondary-text-color)}
        .now-title{font-size:16px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:4px}
        .controls{display:flex;gap:8px;padding:0 16px 12px}.controls button{flex:1;font-size:18px}
        .search{padding:0 16px 12px}.search input{box-sizing:border-box;width:100%;padding:10px 12px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit}
        .sources{padding:0 8px 8px;max-height:520px;overflow:auto}.source{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px;border-radius:10px}
        .source.playing{background:var(--secondary-background-color)}.source.hidden{opacity:.45}.source-main{display:flex;align-items:center;gap:10px;min-width:0;flex:1;cursor:pointer}
        .source img,.cover{width:42px;height:42px;object-fit:cover;border-radius:7px;flex-shrink:0}.cover{font-size:20px}
        .source-text{min-width:0}.source-name{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.source-actions{display:flex;gap:4px}.source-actions button{background:transparent;padding:5px;font-size:18px}
        .playing-mark{color:var(--primary-color);font-size:13px}.empty{padding:24px;text-align:center;color:var(--secondary-text-color)}
        .source[draggable=true]{cursor:grab;border:1px dashed var(--divider-color);margin:3px 0}
      </style>`;

    this.querySelector("#edit").onclick = () => { this._edit = !this._edit; this.render(); };
    this.querySelector("#player").onchange = event => {
      this._selectedPlayer = event.target.value;
      this.render();
    };
    this.querySelector("#previous").onclick = () => playerId && this._call("previous", { entity_id: playerId });
    this.querySelector("#stop").onclick = () => playerId && this._call("stop", { entity_id: playerId });
    this.querySelector("#next").onclick = () => playerId && this._call("next", { entity_id: playerId });
    this.querySelector("#refresh").onclick = () => this._call("refresh");
    const search = this.querySelector("#search");
    search.oninput = event => {
      this._filter = event.target.value;
      const pos = event.target.selectionStart;
      const list = this.querySelector(".sources");
      const scrollTop = list.scrollTop;
      const filtered = ordered.filter(source =>
        (this._edit || !(prefs.hidden || []).includes(source.source_id)) &&
        (source.name || "").toLocaleLowerCase().includes(this._filter.toLocaleLowerCase())
      );
      list.innerHTML = filtered.length ? filtered.map(source => this._sourceMarkup(source, prefs, currentId)).join("") : '<div class="empty">No matching sources</div>';
      list.scrollTop = scrollTop;
      this._bindSourceRows(prefs, order, playerId);
      search.setSelectionRange(pos, pos);
    };
    this._bindSourceRows(prefs, order, playerId);
  }

  _bindSourceRows(prefs, order, playerId) {
    this.querySelectorAll(".source").forEach(row => {
      const id = row.dataset.id;
      row.querySelector(".source-main").onclick = () => {
        if (!this._edit && playerId) this._call("play_source", { source_id: id, entity_id: playerId });
      };
      row.querySelector('[data-action="pin"]').onclick = () => {
        const next = new Set(prefs.pinned || []);
        next.has(id) ? next.delete(id) : next.add(id);
        this._call("set_preferences", { pinned: [...next] });
      };
      row.querySelector('[data-action="hide"]').onclick = () => {
        const next = new Set(prefs.hidden || []);
        next.has(id) ? next.delete(id) : next.add(id);
        this._call("set_preferences", { hidden: [...next] });
      };
      row.ondragstart = () => { this._dragId = id; };
      row.ondragover = event => { if (this._edit) event.preventDefault(); };
      row.ondrop = event => {
        event.preventDefault();
        if (!this._edit || !this._dragId || this._dragId === id) return;
        const nextOrder = [...order];
        const from = nextOrder.indexOf(this._dragId);
        if (from >= 0) nextOrder.splice(from, 1);
        const to = nextOrder.indexOf(id);
        nextOrder.splice(to < 0 ? nextOrder.length : to, 0, this._dragId);
        this._dragId = null;
        this._call("set_preferences", { order: nextOrder });
      };
    });
  }

  static getConfigElement() { return document.createElement("div"); }
  static getStubConfig() { return { entity: "sensor.mediapilot_source_catalog" }; }
}

if (!customElements.get("media-pilot-card")) {
  customElements.define("media-pilot-card", MediaPilotCard);
}
window.customCards = window.customCards || [];
window.customCards.push({
  type: "media-pilot-card",
  name: "MediaPilot",
  description: "Browse the shared catalog and control any Home Assistant media player.",
  preview: true
});
