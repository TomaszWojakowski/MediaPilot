/* MediaPilot Lovelace card — stable shared catalog and configured players. */
const CARD_VERSION = "0.1.0-beta.19";

class MediaPilotCard extends HTMLElement {
  setConfig(config) {
    this.config = { title: "MediaPilot", ...config };
    this._filter = "";
    this._edit = false;
    this._pointerDrag = null;
    this._selectedPlayer = config.default_player || config.player || null;
    this._renderKey = null;
    this._failedImages = new Set();
    this.render(true);
  }

  set hass(hass) {
    this._hass = hass;
    if (this.isConnected) this.render();
  }

  connectedCallback() { this.render(true); }
  getCardSize() { return 6; }

  _call(service, data = {}) {
    return this._hass.callService("media_pilot", service, data);
  }

  _playerSensors() {
    return Object.entries(this._hass.states)
      .filter(([entityId, state]) => entityId.startsWith("sensor.mediapilot_")
        && typeof state.attributes?.media_player === "string")
      .map(([entityId, state]) => ({ sensor_entity_id: entityId, media_player: state.attributes.media_player }))
      .filter(item => this._hass.states[item.media_player]);
  }

  _playerEntities() {
    return this._playerSensors().map(item => {
      const player = this._hass.states[item.media_player];
      return { ...player, sensor_entity_id: item.sensor_entity_id };
    }).sort((a, b) => (a.attributes.friendly_name || a.entity_id)
      .localeCompare(b.attributes.friendly_name || b.entity_id));
  }

  _catalogEntityId() {
    const sensors = this._playerSensors();
    const selected = sensors.find(item => item.media_player === this._playerId());
    if (selected) return selected.sensor_entity_id;
    if (this.config.entity && this._hass.states[this.config.entity]) return this.config.entity;
    return sensors[0]?.sensor_entity_id || null;
  }

  _catalog() {
    const entityId = this._catalogEntityId();
    return entityId ? this._hass.states[entityId] : null;
  }

  _playerId() {
    const players = this._playerEntities();
    if (players.some(player => player.entity_id === this._selectedPlayer)) return this._selectedPlayer;
    const configured = this.config.default_player || this.config.player;
    this._selectedPlayer = players.some(player => player.entity_id === configured)
      ? configured : (players[0]?.entity_id || null);
    return this._selectedPlayer;
  }
  _esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[c]);
  }

  _cover(image, className) {
    if (!image || this._failedImages.has(image)) {
      return '<div class="' + className + '">♫</div>';
    }
    return '<img src="' + this._esc(image) + '" data-image="' + this._esc(image) + '" alt="" loading="lazy">';
  }

  _orderedSources(sources, prefs) {
    const order = prefs.order || [];
    const byId = new Map(sources.map(source => [source.source_id, source]));
    const ordered = order.map(id => byId.get(id)).filter(Boolean);
    for (const source of sources) {
      if (!ordered.some(item => item.source_id === source.source_id)) ordered.push(source);
    }
    return ordered;
  }

  _visibleSources() {
    const entity = this._catalog();
    const attrs = entity?.attributes || {};
    return this._orderedSources(attrs.sources || [], attrs.preferences || {})
      .filter(source => (source.name || "").toLocaleLowerCase()
        .includes(this._filter.toLocaleLowerCase()));
  }

  _sourceMarkup(source, currentId) {
    const playing = source.source_id === currentId;
    return `
      <div class="source ${playing ? "playing" : ""}" data-id="${this._esc(source.source_id)}">
        ${this._edit ? '<button class="drag-handle" type="button" aria-label="Przesuń źródło" title="Przytrzymaj i przesuń"><ha-icon icon="mdi:drag"></ha-icon></button>' : ""}
        <div class="source-main">
          ${this._cover(source.image, "cover")}
          <div class="source-text">
            <div class="source-name">${this._esc(source.name)}</div>
            <div class="source-meta">${this._esc(source.media_type)}</div>
          </div>
          ${playing ? '<span class="playing-mark">▶</span>' : ""}
        </div>
      </div>`;
  }

  _bindImages() {
    this.querySelectorAll("img[data-image]").forEach(img => {
      img.onerror = () => {
        const url = img.dataset.image;
        this._failedImages.add(url);
        const fallback = document.createElement("div");
        fallback.className = img.closest(".now") ? "now-cover" : "cover";
        fallback.textContent = "♫";
        img.replaceWith(fallback);
      };
    });
  }

  _renderSources() {
    const entity = this._catalog();
    const sources = entity?.attributes?.sources || [];
    const player = this._hass.states[this._playerId()];
    const currentId = entity?.attributes?.current_source_id;
    const hasActivePlayback = ["playing", "paused", "buffering"].includes(player?.state);
    const current = sources.find(source => source.source_id === currentId)
      || (hasActivePlayback
        ? sources.find(source => source.provider_id === player?.attributes?.media_content_id)
        : null);
    const list = this.querySelector(".sources");
    if (!list) return;
    const visible = this._visibleSources();
    list.innerHTML = visible.length
      ? visible.map(source => this._sourceMarkup(source, current?.source_id)).join("")
      : '<div class="empty">No matching sources</div>';
    this._bindImages();
    this._bindSourceRows();
    this._bindPointerReorder();
  }

  _updatePlayback() {
    if (!this._hass || !this.config) return;
    const playerId = this._playerId();
    const player = playerId ? this._hass.states[playerId] : null;
    const attrs = player?.attributes || {};
    const entity = this._catalog();
    const sources = entity?.attributes?.sources || [];
    const currentId = entity?.attributes?.current_source_id;
    const hasActivePlayback = ["playing", "paused", "buffering"].includes(player?.state);
    const current = sources.find(source => source.source_id === currentId)
      || (hasActivePlayback
        ? sources.find(source => source.provider_id === attrs.media_content_id)
        : null);
    const state = player?.state || "unavailable";
    const nowLabel = this.querySelector(".now-label");
    const nowTitle = this.querySelector(".now-title");
    const nowArtist = this.querySelector(".now-artist");
    const playButton = this.querySelector("#play-stop");
    const cover = this.querySelector(".now .now-media");
    if (nowLabel) nowLabel.textContent = "NOW PLAYING · " + state;
    if (nowTitle) nowTitle.textContent = attrs.media_title || current?.name || "Nothing playing";
    if (nowArtist) nowArtist.textContent = attrs.media_artist || playerId || "No media player selected";
    if (playButton) {
      playButton.innerHTML = '<ha-icon icon="mdi:' + (state === "playing" ? "stop" : "play") + '"></ha-icon>';
      playButton.title = state === "playing" ? "Stop" : "Play";
      playButton.disabled = !playerId;
    }
    if (cover) {
      const image = attrs.entity_picture;
      const oldImage = cover.querySelector("img");
      const oldUrl = oldImage?.dataset.image;
      if (image !== oldUrl) {
        cover.innerHTML = this._cover(image, "now-cover");
        this._bindImages();
      }
    }
    this.querySelectorAll(".source").forEach(row => {
      row.classList.toggle("playing", row.dataset.id === current?.source_id);
      const mark = row.querySelector(".playing-mark");
      if (row.dataset.id === current?.source_id && !mark) {
        row.querySelector(".source-main").insertAdjacentHTML("beforeend", '<span class="playing-mark">▶</span>');
      } else if (row.dataset.id !== current?.source_id && mark) mark.remove();
    });
  }

  render(force = false) {
    if (!this._hass || !this.config) return;
    const entity = this._catalog();
    const attrs = entity?.attributes || {};
    const sources = attrs.sources || [];
    const prefs = attrs.preferences || {};
    const players = this._playerEntities();
    const playerId = this._playerId();
    const key = JSON.stringify({
      sources: sources.map(s => [s.source_id, s.name, s.media_type, s.image]),
      order: prefs.order || [],
      players: players.map(p => [p.entity_id, p.attributes.friendly_name]),
      selected: this._selectedPlayer, edit: this._edit, filter: this._filter, title: this.config.title
    });
    if (!force && key === this._renderKey) {
      this._updatePlayback();
      return;
    }
    this._renderKey = key;
    this.innerHTML = `
      <ha-card>
        <div class="header">
          <div><div class="title">${this._esc(this.config.title)}</div>
          <div class="subtitle">${sources.length} shared sources</div></div>
          <button class="edit" id="edit">${this._edit ? "Zakończ" : "Organizuj"}</button>
        </div>
        <div class="player-picker">
          <label for="player">ODTWARZACZ</label>
          <select id="player" ${players.length ? "" : "disabled"}>
            ${players.map(item => '<option value="' + this._esc(item.entity_id) + '" ' + (item.entity_id === playerId ? "selected" : "") + '>' + this._esc(item.attributes.friendly_name || item.entity_id) + '</option>').join("")}
          </select>
          ${players.length ? "" : '<div class="empty-player">Wybierz odtwarzacze w opcjach integracji MediaPilot.</div>'}
        </div>
        <div class="now">
          <div class="now-media">${this._cover(null, "now-cover")}</div>
          <div class="now-text">
            <div class="now-label">NOW PLAYING</div>
            <div class="now-title">Nothing playing</div>
            <div class="now-artist">${this._esc(playerId || "No media player selected")}</div>
          </div>
        </div>
        <div class="controls">
          <button id="previous" title="Previous" ${playerId ? "" : "disabled"}><ha-icon icon="mdi:skip-previous"></ha-icon></button>
          <button id="play-stop" title="Play/Stop" ${playerId ? "" : "disabled"}><ha-icon icon="mdi:play"></ha-icon></button>
          <button id="next" title="Next" ${playerId ? "" : "disabled"}><ha-icon icon="mdi:skip-next"></ha-icon></button>
        </div>
        <div class="search"><input id="search" type="search" placeholder="Szukaj źródła…" value="${this._esc(this._filter)}"></div>
        <div class="sources"></div>
      </ha-card>
      <style>
        ha-card{overflow:hidden;color:var(--primary-text-color)}
        .header{display:flex;justify-content:space-between;align-items:center;padding:16px 16px 10px}
        .title{font-size:20px;font-weight:600}.subtitle,.source-meta,.now-artist{font-size:12px;color:var(--secondary-text-color);margin-top:3px}
        button{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:0;border-radius:8px;padding:8px 11px;cursor:pointer}
        button:disabled{opacity:.35;cursor:not-allowed}.edit{font-size:13px}
        .player-picker{padding:4px 16px 12px}.player-picker label{display:block;font-size:10px;letter-spacing:.08em;color:var(--secondary-text-color);margin-bottom:5px}
        .player-picker select{box-sizing:border-box;width:100%;padding:10px 12px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit}
        .empty-player{font-size:12px;color:var(--secondary-text-color);padding-top:7px}
        .now{display:flex;gap:12px;align-items:center;padding:12px 16px}.now-media{width:64px;height:64px;flex-shrink:0}
        .now img,.now-cover{width:64px;height:64px;object-fit:cover;border-radius:8px}.now-cover,.cover{display:grid;place-items:center;background:var(--secondary-background-color);font-size:25px}
        .now-text{min-width:0}.now-label{font-size:10px;letter-spacing:.08em;color:var(--secondary-text-color)}
        .now-title{font-size:16px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:4px}
        .controls{display:flex;gap:8px;padding:0 16px 12px}.controls button{flex:1;display:grid;place-items:center;font-size:20px;min-height:42px}
        .controls ha-icon{--mdc-icon-size:22px}
        .search{padding:0 16px 12px}.search input{box-sizing:border-box;width:100%;padding:10px 12px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit}
        .sources{padding:0 8px 8px;max-height:520px;overflow:auto}.source{display:flex;align-items:center;gap:8px;padding:8px;border-radius:10px}
        .source.playing{background:var(--secondary-background-color)}.source-main{display:flex;align-items:center;gap:10px;min-width:0;flex:1;cursor:pointer}
        .source img,.cover{width:42px;height:42px;object-fit:cover;border-radius:7px;flex-shrink:0}.cover{font-size:20px}
        .source-text{min-width:0}.source-name{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .playing-mark{color:var(--primary-color);font-size:13px}.empty{padding:24px;text-align:center;color:var(--secondary-text-color)}
        .source{margin:2px 0}.source.organizing{border:1px dashed var(--divider-color)}
        .drag-handle{display:grid;place-items:center;flex:0 0 34px;min-height:42px;padding:4px;background:transparent;color:var(--secondary-text-color);cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none}
        .drag-handle ha-icon{--mdc-icon-size:22px}.source.dragging{opacity:.45}.source.drop-target{outline:2px solid var(--primary-color)}
      </style>`;

    this.querySelector("#edit").onclick = () => { this._edit = !this._edit; this._renderKey = null; this.render(); };
    this.querySelector("#player").onchange = event => {
      this._selectedPlayer = event.target.value;
      this._renderKey = null;
      this.render();
    };
    this.querySelector("#previous").onclick = () => playerId && this._call("previous", { entity_id: playerId });
    this.querySelector("#play-stop").onclick = () => {
      if (!playerId) return;
      if (this._hass.states[playerId]?.state === "playing") this._call("stop", { entity_id: playerId });
      else this._hass.callService("media_player", "media_play", { entity_id: playerId });
    };
    this.querySelector("#next").onclick = () => playerId && this._call("next", { entity_id: playerId });
    const search = this.querySelector("#search");
    search.oninput = event => {
      this._filter = event.target.value;
      this._renderSources();
    };
    this._renderSources();
    this._bindImages();
    this._bindPointerReorder();
    this._updatePlayback();
  }

  _bindSourceRows() {
    const playerId = this._playerId();
    this.querySelectorAll(".source").forEach(row => {
      const id = row.dataset.id;
      row.querySelector(".source-main").onclick = () => {
        if (!this._edit && playerId) this._call("play_source", { source_id: id, entity_id: playerId });
      };
    });
  }

  _bindPointerReorder() {
    const list = this.querySelector(".sources");
    if (!list || !this._edit) return;

    list.querySelectorAll(".source").forEach(row => row.classList.add("organizing"));

    // Keep the gesture on the card host. Rows are moved during sorting, so
    // neither the handle nor the list is a safe pointer-capture target.
    list.onpointerdown = event => {
      const path = event.composedPath?.() || [event.target];
      const handle = path.find(node => node?.classList?.contains("drag-handle"));
      if (!handle || !this._edit || (event.pointerType === "mouse" && event.button !== 0)) return;
      const row = handle.closest(".source");
      if (!row) return;

      event.preventDefault();
      event.stopPropagation();
      this._pointerDrag = {
        id: row.dataset.id,
        pointerId: event.pointerId,
        list,
        moved: false
      };
      row.classList.add("dragging");
      try {
        this.setPointerCapture(event.pointerId);
      } catch (_) {
        // Pointer events can still bubble to the card host in older browsers.
      }
    };

    this.onpointermove = event => {
      const drag = this._pointerDrag;
      if (!drag || drag.pointerId !== event.pointerId) return;
      event.preventDefault();

      const rows = [...list.querySelectorAll(".source")];
      const draggedRow = rows.find(item => item.dataset.id === drag.id);
      if (!draggedRow) return;

      // Find the insertion point from row geometry instead of elementFromPoint.
      // This remains reliable while pointer capture retargets pointer events.
      const otherRows = rows.filter(item => item !== draggedRow);
      let reference = null;
      for (const row of otherRows) {
        const rect = row.getBoundingClientRect();
        if (event.clientY < rect.top + rect.height / 2) {
          reference = row;
          break;
        }
      }

      const currentNext = draggedRow.nextElementSibling;
      if (reference !== currentNext) {
        list.insertBefore(draggedRow, reference);
        drag.moved = true;
      }

      const bounds = list.getBoundingClientRect();
      const edge = 42;
      if (event.clientY < bounds.top + edge) list.scrollTop -= 14;
      else if (event.clientY > bounds.bottom - edge) list.scrollTop += 14;
    };

    const finish = event => {
      const drag = this._pointerDrag;
      if (!drag || drag.pointerId !== event.pointerId) return;
      this._pointerDrag = null;
      list.querySelectorAll(".source").forEach(item =>
        item.classList.remove("dragging", "drop-target")
      );
      try {
        if (this.hasPointerCapture(event.pointerId)) this.releasePointerCapture(event.pointerId);
      } catch (_) {
        // The pointer may already have been released by the browser.
      }
      if (!drag.moved) return;

      const visibleOrder = [...list.querySelectorAll(".source")].map(item => item.dataset.id);
      const entity = this._catalog();
      const allSources = entity?.attributes?.sources || [];
      const oldOrder = entity?.attributes?.preferences?.order || [];
      const visible = new Set(visibleOrder);
      const remaining = oldOrder.filter(id => !visible.has(id));
      for (const source of allSources) {
        if (!visible.has(source.source_id) && !remaining.includes(source.source_id)) {
          remaining.push(source.source_id);
        }
      }
      this._call("set_preferences", { order: [...visibleOrder, ...remaining] });
    };

    this.onpointerup = finish;
    this.onpointercancel = finish;
    this.ongotpointercapture = () => {};
  }

  static getConfigElement() { return document.createElement("div"); }
  static getStubConfig() { return {}; }
}

if (!customElements.get("media-pilot-card")) {
  customElements.define("media-pilot-card", MediaPilotCard);
}
window.customCards = window.customCards || [];
window.customCards.push({
  type: "media-pilot-card",
  name: "MediaPilot",
  description: "Browse the shared catalog and control MediaPilot-configured media players.",
  preview: true
});
