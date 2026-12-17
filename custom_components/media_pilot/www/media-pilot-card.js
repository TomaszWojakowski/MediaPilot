/* MediaPilot Lovelace card — stable shared catalog and configured players. */
const CARD_VERSION = "0.1.0-beta.20";

class MediaPilotCard extends HTMLElement {
  setConfig(config) {
    this.config = { title: "MediaPilot", ...config };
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
    return this._orderedSources(attrs.sources || [], attrs.preferences || {});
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
    const playButton = this.querySelector("#play-stop");
    if (playButton) {
      playButton.innerHTML = '<ha-icon icon="mdi:' + (state === "playing" ? "stop" : "play") + '"></ha-icon>';
      playButton.title = state === "playing" ? "Stop" : "Play";
      playButton.disabled = !playerId;
    }
    const volume = Number(attrs.volume_level ?? 0);
    const volumeSlider = this.querySelector("#volume");
    const volumeValue = this.querySelector("#volume-value");
    const volumeIcon = this.querySelector("#volume-icon");
    if (volumeSlider && document.activeElement !== volumeSlider) volumeSlider.value = String(Math.round(volume * 100));
    if (volumeValue) volumeValue.textContent = Math.round(volume * 100) + "%";
    if (volumeIcon) volumeIcon.setAttribute("icon", "mdi:" + (volume === 0 ? "volume-mute" : volume < 0.35 ? "volume-low" : volume < 0.7 ? "volume-medium" : "volume-high"));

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
      selected: this._selectedPlayer, edit: this._edit
    });
    if (!force && key === this._renderKey) {
      this._updatePlayback();
      return;
    }
    this._renderKey = key;
    this.innerHTML = \`
      <ha-card>
        <div class="topbar">
          <select id="player" aria-label="Odtwarzacz" \${players.length ? "" : "disabled"}>
            \${players.map(item => '<option value="' + this._esc(item.entity_id) + '" ' + (item.entity_id === playerId ? "selected" : "") + '>' + this._esc(item.attributes.friendly_name || item.entity_id) + '</option>').join("")}
          </select>
          <button class="icon-button organize \${this._edit ? "active" : ""}" id="edit" title="\${this._edit ? "Zakończ organizowanie" : "Organizuj źródła"}" aria-label="\${this._edit ? "Zakończ organizowanie" : "Organizuj źródła"}"><ha-icon icon="mdi:sort"></ha-icon></button>
        </div>
        \${players.length ? "" : '<div class="empty-player">Wybierz odtwarzacze w opcjach integracji MediaPilot.</div>'}
        <div class="controls">
          <button id="previous" title="Poprzednie źródło" \${playerId ? "" : "disabled"}><ha-icon icon="mdi:skip-previous"></ha-icon></button>
          <button id="play-stop" title="Play/Stop" \${playerId ? "" : "disabled"}><ha-icon icon="mdi:play"></ha-icon></button>
          <button id="next" title="Następne źródło" \${playerId ? "" : "disabled"}><ha-icon icon="mdi:skip-next"></ha-icon></button>
        </div>
        <div class="volume-row">
          <ha-icon id="volume-icon" icon="mdi:volume-high"></ha-icon>
          <input id="volume" type="range" min="0" max="100" step="1" value="\${Math.round(Number(this._hass.states[playerId]?.attributes?.volume_level ?? 0) * 100)}" aria-label="Głośność" \${playerId ? "" : "disabled"}>
          <span id="volume-value">\${Math.round(Number(this._hass.states[playerId]?.attributes?.volume_level ?? 0) * 100)}%</span>
        </div>
        <div class="sources"></div>
      </ha-card>
      <style>
        ha-card{overflow:hidden;color:var(--primary-text-color)}
        .topbar{display:flex;align-items:center;gap:8px;padding:8px 10px 4px}
        .topbar select{flex:1;min-width:0;padding:7px 9px;border:1px solid var(--divider-color);border-radius:7px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit;font-size:13px}
        button{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:0;border-radius:8px;padding:5px;cursor:pointer}
        button:disabled{opacity:.35;cursor:not-allowed}
        .icon-button{width:34px;height:34px;display:grid;place-items:center;background:transparent;color:var(--secondary-text-color)}
        .icon-button ha-icon{--mdc-icon-size:21px}.icon-button.active{color:var(--primary-color);background:var(--secondary-background-color)}
        .empty-player{font-size:11px;color:var(--secondary-text-color);padding:4px 12px}
        .controls{display:flex;justify-content:center;align-items:center;gap:14px;padding:5px 12px 7px}
        .controls button{width:38px;height:34px;display:grid;place-items:center;background:transparent}
        .controls button:nth-child(2){width:42px;height:38px;background:var(--secondary-background-color)}
        .controls ha-icon{--mdc-icon-size:23px}
        .volume-row{display:flex;align-items:center;gap:9px;padding:0 14px 9px;color:var(--secondary-text-color)}
        .volume-row ha-icon{--mdc-icon-size:19px;flex-shrink:0}
        .volume-row input{flex:1;min-width:0;height:4px;accent-color:var(--primary-color);cursor:pointer}
        .volume-row span{width:34px;text-align:right;font-size:11px;font-variant-numeric:tabular-nums}
        .sources{padding:2px 8px 7px;max-height:300px;overflow:auto}
        .source{display:flex;align-items:center;gap:6px;padding:5px 7px;border-radius:8px;margin:1px 0}
        .source.playing{background:var(--secondary-background-color)}
        .source-main{display:flex;align-items:center;gap:9px;min-width:0;flex:1;cursor:pointer}
        .source img,.cover{width:32px;height:32px;object-fit:cover;border-radius:6px;flex-shrink:0}
        .cover{display:grid;place-items:center;background:var(--secondary-background-color);font-size:17px}
        .source-text{min-width:0}.source-name{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .source-meta{display:none}.playing-mark{color:var(--primary-color);font-size:12px}
        .empty{padding:16px;text-align:center;color:var(--secondary-text-color);font-size:12px}
        .source.organizing{border:1px dashed var(--divider-color)}
        .drag-handle{display:grid;place-items:center;flex:0 0 30px;min-height:34px;padding:2px;background:transparent;color:var(--secondary-text-color);cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none}
        .drag-handle ha-icon{--mdc-icon-size:19px}.source.dragging{opacity:.45}.source.drop-target{outline:2px solid var(--primary-color)}
      </style>\`;    this.querySelector("#edit").onclick = () => { this._edit = !this._edit; this._renderKey = null; this.render(); };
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
    this.querySelector("#volume").oninput = event => {
      const value = Number(event.target.value);
      this.querySelector("#volume-value").textContent = value + "%";
      this.querySelector("#volume-icon").setAttribute("icon", "mdi:" + (value === 0 ? "volume-mute" : value < 35 ? "volume-low" : value < 70 ? "volume-medium" : "volume-high"));
      if (playerId) this._hass.callService("media_player", "volume_set", { entity_id: playerId, volume_level: value / 100 });
    };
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
