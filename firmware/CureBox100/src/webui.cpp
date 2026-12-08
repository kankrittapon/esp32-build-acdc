#include "webui.h"

#include <ArduinoJson.h>
#include <ArduinoOTA.h>
#include <ESPmDNS.h>
#include <WebServer.h>
#include <WiFi.h>
#include <esp_task_wdt.h>
#include <math.h>

#include "config.h"
#include "control.h"
#include "settings.h"

static WebServer server(80);
static uint32_t rebootAt = 0;

// ---------------------------------------------------------------------------
// dashboard (single file, no external assets)
// ---------------------------------------------------------------------------
static const char INDEX_HTML[] PROGMEM = R"HTML(<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CureBox 100</title>
<style>
:root{--bg:#0d1117;--card:#161b22;--line:#30363d;--txt:#e6edf3;--dim:#8b949e;
--hot:#ff9f45;--ok:#3fb950;--bad:#f85149;--cool:#58a6ff}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 70% -10%,#1b2430 0,var(--bg) 55%);
color:var(--txt);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh}
header{display:flex;align-items:center;justify-content:space-between;gap:12px;
padding:18px 22px;border-bottom:1px solid var(--line)}
h1{font-size:20px;margin:0;letter-spacing:.5px}
h1 span{color:var(--hot)}
#conn{font-size:12px;color:var(--dim)}
main{max-width:1080px;margin:0 auto;padding:18px 16px 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.label{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--dim)}
.value{font-size:32px;font-weight:650;font-variant-numeric:tabular-nums}
.value small{font-size:15px;color:var(--dim);font-weight:400;margin-left:4px}
.big .value{font-size:54px;line-height:1.05}
.pill{display:inline-block;margin-top:6px;padding:2px 10px;border-radius:999px;font-size:12px;
font-weight:600;border:1px solid var(--line)}
.pill.RUN{background:#3a2408;color:var(--hot);border-color:#7a4a12}
.pill.IDLE{background:#10261a;color:var(--ok);border-color:#1f5136}
.pill.FAULT{background:#3a1114;color:var(--bad);border-color:#7a2228}
.pill.DONE{background:#0d2338;color:var(--cool);border-color:#1d4a70}
.pill.PAUSE{background:#2d2411;color:#e3b341;border-color:#6b5518}
.pill.BOOT{background:#21262d;color:var(--dim)}
.row{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
button{font:inherit;font-size:14px;padding:9px 14px;border-radius:10px;cursor:pointer;
border:1px solid var(--line);background:#21262d;color:var(--txt)}
button:hover{border-color:#6e7681}
button.primary{background:#1f6feb;border-color:#1f6feb}
button.hot{background:#9e4a00;border-color:#c96a13}
button.danger{background:#8b1d24;border-color:#b6232c}
button:disabled{opacity:.35;cursor:not-allowed}
h2{font-size:14px;margin:0 0 10px;color:var(--dim);text-transform:uppercase;letter-spacing:.08em}
table{width:100%;border-collapse:collapse;font-size:14px}
td{padding:5px 0;border-bottom:1px solid #21262d}
td:last-child{text-align:right;font-variant-numeric:tabular-nums}
progress{width:100%;height:10px;accent-color:var(--hot);margin-top:8px}
pre#log{height:180px;overflow:auto;margin:0;font:12px/1.5 ui-monospace,Consolas,monospace;color:#c9d1d9;white-space:pre-wrap}
details summary{cursor:pointer;color:var(--dim);font-size:14px}
input{width:100%;padding:8px 10px;border-radius:8px;border:1px solid var(--line);
background:#0d1117;color:var(--txt);font:inherit;margin:4px 0 10px}
.set{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:0 12px}
.hint{color:var(--dim);font-size:12px;margin-top:6px}
#warn{display:none;margin-top:12px;border-color:#6b5518;color:#e3b341}
</style></head><body>
<header><h1>Cure<span>Box</span> 100</h1><div id="conn">connecting…</div></header>
<main>
<section class="grid">
  <div class="card big"><div class="label">Chamber</div>
    <div class="value"><span id="temp">--</span><small>°C</small></div>
    <div id="state" class="pill BOOT">BOOT</div></div>
  <div class="card"><div class="label">Setpoint</div><div class="value"><span id="sp">--</span><small>°C</small></div>
    <div class="hint" id="target"></div></div>
  <div class="card"><div class="label">Heater duty</div><div class="value"><span id="duty">--</span><small>%</small></div>
    <div class="hint" id="heater"></div></div>
  <div class="card"><div class="label">Humidity</div><div class="value"><span id="rh">--</span><small>%</small></div>
    <div class="hint" id="amb"></div></div>
  <div class="card"><div class="label">Hold</div><div class="value" id="hold" style="font-size:24px">--</div>
    <progress id="prog" value="0" max="100"></progress></div>
  <div class="card"><div class="label">Limit sensor</div><div class="value"><span id="limit">--</span><small>°C</small></div>
    <div class="hint" id="door"></div></div>
</section>

<div id="warn" class="card"></div>

<section class="card" style="margin-top:12px">
  <h2>Run</h2>
  <div class="row">
    <button class="hot" id="b0" onclick="start(0)">Plaster 40 °C · 8 h · vent open</button>
    <button class="primary" id="b1" onclick="start(1)">Resin 55 °C · 4 h</button>
    <button class="primary" id="b2" onclick="start(2)">Resin 60 °C · 2 h</button>
  </div>
  <div class="row">
    <button class="danger" id="bstop" onclick="cmd('/api/stop')">Stop</button>
    <button id="breset" onclick="cmd('/api/reset')">Reset fault</button>
    <button id="back" onclick="cmd('/api/ack')">Finish / acknowledge</button>
  </div>
  <div class="row" style="align-items:center;margin-top:14px">
    <span class="label">Trim target</span>
    <button onclick="trim(-0.5)">−0.5</button>
    <strong id="trim" style="min-width:56px;text-align:center">0.0</strong>
    <button onclick="trim(0.5)">+0.5</button>
    <span class="hint" style="margin:0">allowed ±5 °C while running</span>
  </div>
</section>

<section class="card" style="margin-top:12px">
  <h2>Status</h2>
  <table>
    <tr><td>Profile</td><td id="profile">--</td></tr>
    <tr><td>Elapsed</td><td id="elapsed">--</td></tr>
    <tr><td>Chamber / limit sensor</td><td id="sensors">--</td></tr>
    <tr><td>Door</td><td id="door2">--</td></tr>
    <tr><td>Fault</td><td id="fault">--</td></tr>
    <tr><td>Network</td><td id="net">--</td></tr>
    <tr><td>Firmware</td><td id="fw">--</td></tr>
    <tr><td>Total heater time</td><td id="total">--</td></tr>
  </table>
</section>

<section class="card" style="margin-top:12px">
  <h2>Event log</h2>
  <pre id="log">loading…</pre>
</section>

<details class="card" style="margin-top:12px">
  <summary>Settings (Wi-Fi, PID, calibration)</summary>
  <h2 style="margin-top:14px">Wi-Fi — saved, then reboot</h2>
  <div class="set">
    <div><label class="label">SSID</label><input id="ssid" maxlength="32" placeholder="home wifi"></div>
    <div><label class="label">Password</label><input id="pass" type="password" maxlength="64" placeholder="leave blank to keep"></div>
  </div>
  <button onclick="saveWifi()">Save Wi-Fi &amp; reboot</button>

  <h2 style="margin-top:22px">PID</h2>
  <div class="set">
    <div><label class="label">Kp</label><input id="kp" type="number" step="0.1" min="0" max="50"></div>
    <div><label class="label">Ki</label><input id="ki" type="number" step="0.005" min="0" max="2"></div>
    <div><label class="label">Kd</label><input id="kd" type="number" step="0.1" min="0" max="100"></div>
  </div>
  <button onclick="savePid()">Save PID</button>

  <h2 style="margin-top:22px">Sensor calibration offset (°C)</h2>
  <div class="set">
    <div><label class="label">Chamber</label><input id="off1" type="number" step="0.1" min="-10" max="10"></div>
    <div><label class="label">Limit</label><input id="off2" type="number" step="0.1" min="-10" max="10"></div>
    <div><label class="label">Ambient</label><input id="off3" type="number" step="0.1" min="-10" max="10"></div>
  </div>
  <button onclick="saveCal()">Save calibration</button>
  <p class="hint">OTA: hostname <b>curebox.local</b>, password in firmware README.
  AP fallback: <b>192.168.4.1</b> (SSID CureBox100).</p>
</details>
</main>
<script>
const $=id=>document.getElementById(id);
let busy=false, filled=false;
const fmt=s=>{s=Math.max(0,Math.floor(s||0));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;
  return (h?String(h).padStart(2,'0')+':':'')+String(m).padStart(2,'0')+':'+String(x).padStart(2,'0')};
const n=(v,d=1)=>(v===null||v===undefined||Number.isNaN(v))?'--':Number(v).toFixed(d);
async function api(u,o){const r=await fetch(u,o);return r.json().catch(()=>({}))}
async function cmd(u){if(busy)return;busy=true;await api(u,{method:'POST'});busy=false;refresh()}
function start(p){cmd('/api/start?profile='+p)}
function trim(d){cmd('/api/trim?value='+d)}
async function refresh(){
  try{
    const s=await api('/api/status');
    $('conn').textContent='online · '+s.ip;
    $('temp').textContent=s.chamber_ok?n(s.temp,1):'--';
    $('sp').textContent=n(s.setpoint,1);
    $('duty').textContent=n(s.duty,0);
    $('rh').textContent=s.sht_ok?n(s.rh,0):'--';
    $('limit').textContent=s.limit_ok?n(s.limit,1):'--';
    $('amb').textContent='ambient '+(s.ambient_ok?n(s.ambient,1):'--')+' °C';
    $('heater').textContent=s.heater?'heater ON':'heater off';
    $('target').textContent='target '+n(s.target,1)+' °C · trim '+n(s.trim,1);
    $('trim').textContent=n(s.trim,1);
    $('state').textContent=s.state;
    $('state').className='pill '+s.state;
    const left=Math.max(0,(s.hold_total||0)-(s.hold_done||0));
    $('hold').textContent=s.state==='RUN'||s.state==='PAUSE'?fmt(left):(s.state==='DONE'?fmt(s.hold_done):'--');
    $('prog').value=s.hold_total?Math.min(100,100*(s.hold_done||0)/s.hold_total):0;
    $('profile').textContent=s.profile_name||s.profile;
    $('elapsed').textContent=fmt(s.elapsed);
    $('sensors').textContent='chamber '+(s.chamber_ok?'OK':'LOST')+' · limit '+(s.limit_ok?'OK':'LOST')+' · SHT31 '+(s.sht_ok?'OK':'--');
    $('door').textContent=s.door?'door OPEN':'door closed';
    $('door2').textContent=s.door?'OPEN':'closed';
    $('fault').textContent=s.fault?('E'+String(s.fault).padStart(2,'0')+' · '+s.fault_text):'none';
    $('net').textContent=s.ip+' · '+s.ap;
    $('fw').textContent=s.version+' · up '+fmt(s.uptime);
    $('total').textContent=n(s.total_hours,1)+' h';
    if(!filled){filled=true;$('ssid').value=s.ssid||'';$('kp').value=s.kp;$('ki').value=s.ki;$('kd').value=s.kd;
      $('off1').value=s.off1;$('off2').value=s.off2;$('off3').value=s.off3;}
    const idle=s.state==='IDLE';
    for(const i of [0,1,2]) $('b'+i).disabled=!idle;
    $('bstop').disabled=!(s.state==='RUN'||s.state==='PAUSE');
    $('breset').disabled=(s.state!=='FAULT');
    $('back').disabled=(s.state!=='DONE');
    if(s.warning){$('warn').style.display='block';$('warn').textContent='Warning: '+s.warning_text}
    else $('warn').style.display='none';
  }catch(e){$('conn').textContent='offline'}
}
async function refreshLog(){try{const r=await fetch('/api/events');$('log').textContent=await r.text()}catch(e){}}
async function saveWifi(){
  const body={ssid:$('ssid').value,pass:$('pass').value};
  const r=await api('/api/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(r.ok){$('conn').textContent='rebooting…';setTimeout(()=>location.reload(),8000)}
}
async function savePid(){
  const body={kp:+$('kp').value,ki:+$('ki').value,kd:+$('kd').value};
  await api('/api/pid',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});refresh();
}
async function saveCal(){
  const body={chamber:+$('off1').value,limit:+$('off2').value,ambient:+$('off3').value};
  await api('/api/cal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});refresh();
}
refresh();refreshLog();setInterval(refresh,2000);setInterval(refreshLog,4000);
</script></body></html>)HTML";

// ---------------------------------------------------------------------------
// helpers
// ---------------------------------------------------------------------------
template <typename T>
static void sendJson(T &doc) {
  String out;
  serializeJson(doc, out);
  server.send(200, "application/json", out);
}

const char *webuiIp() {
  static char buf[20];
  if (WiFi.status() == WL_CONNECTED) {
    WiFi.localIP().toString().toCharArray(buf, sizeof(buf));
  } else {
    snprintf(buf, sizeof(buf), "0.0.0.0");
  }
  return buf;
}

const char *webuiApIp() {
  static char buf[20];
  WiFi.softAPIP().toString().toCharArray(buf, sizeof(buf));
  return buf;
}

static void handleStatus() {
  const Status &s = controlStatus();
  StaticJsonDocument<1536> doc;
  doc["state"] = stateName(s.state);
  doc["profile"] = (uint8_t)s.profile;
  doc["profile_name"] = profileName(s.profile);
  doc["temp"] = s.chamberC;
  doc["limit"] = s.limitC;
  doc["ambient"] = s.ambientC;
  doc["rh"] = s.rh;
  doc["chamber_ok"] = s.chamberOk;
  doc["limit_ok"] = s.limitOk;
  doc["ambient_ok"] = s.ambientOk;
  doc["sht_ok"] = s.shtOk;
  doc["door"] = s.doorOpen;
  doc["heater"] = s.heaterOn;
  doc["target"] = s.targetC;
  doc["setpoint"] = s.setpointC;
  doc["trim"] = s.targetC - PROFILES[(uint8_t)s.profile].targetC;
  doc["duty"] = s.dutyPct;
  doc["elapsed"] = s.elapsedSec;
  doc["hold_done"] = s.holdDoneSec;
  doc["hold_total"] = s.holdTotalSec;
  doc["fault"] = s.faultCode;
  doc["fault_text"] = faultText(s.faultCode);
  doc["warning"] = s.warningCode;
  doc["warning_text"] = warningText(s.warningCode);
  doc["ip"] = webuiIp();
  doc["ap"] = webuiApIp();
  doc["version"] = FW_VERSION;
  doc["uptime"] = millis() / 1000UL;
  doc["total_hours"] = settings.totalMinutes / 60.0f;
  doc["ssid"] = settings.wifiSsid;
  doc["kp"] = settings.kp;
  doc["ki"] = settings.ki;
  doc["kd"] = settings.kd;
  doc["off1"] = settings.offChamber;
  doc["off2"] = settings.offLimit;
  doc["off3"] = settings.offAmbient;
  sendJson(doc);
}

static void handleEvents() {
  String out;
  const uint8_t count = eventCount();
  for (uint8_t i = 0; i < count; i++) {
    out += eventAt(i);
    out += '\n';
  }
  server.send(200, "text/plain; charset=utf-8", out);
}

static void handleStart() {
  if (!server.hasArg("profile")) {
    server.send(400, "application/json", "{\"error\":\"profile\"}");
    return;
  }
  const int p = server.arg("profile").toInt();
  if (p < 0 || p >= PROFILE_COUNT) {
    server.send(400, "application/json", "{\"error\":\"range\"}");
    return;
  }
  controlStart((ProfileId)p);
  server.send(200, "application/json", "{\"ok\":true}");
}

static void handleStop() {
  controlAbort();
  server.send(200, "application/json", "{\"ok\":true}");
}

static void handleReset() {
  controlReset();
  server.send(200, "application/json", "{\"ok\":true}");
}

static void handleAck() {
  controlAcknowledge();
  server.send(200, "application/json", "{\"ok\":true}");
}

static void handleTrim() {
  if (!server.hasArg("value")) {
    server.send(400, "application/json", "{\"error\":\"value\"}");
    return;
  }
  controlTrimBy(server.arg("value").toFloat());
  server.send(200, "application/json", "{\"ok\":true}");
}

static void handleConfig() {
  StaticJsonDocument<256> doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"error\":\"json\"}");
    return;
  }
  const char *ssid = doc["ssid"] | "";
  const char *pass = doc["pass"] | "";
  strncpy(settings.wifiSsid, ssid, sizeof(settings.wifiSsid) - 1);
  settings.wifiSsid[sizeof(settings.wifiSsid) - 1] = 0;
  if (strlen(pass) > 0) {
    strncpy(settings.wifiPass, pass, sizeof(settings.wifiPass) - 1);
    settings.wifiPass[sizeof(settings.wifiPass) - 1] = 0;
  }
  settingsSave();
  logEvent("WiFi config saved - reboot");
  server.send(200, "application/json", "{\"ok\":true,\"reboot\":true}");
  rebootAt = millis() + 900;
}

static void handlePid() {
  StaticJsonDocument<192> doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"error\":\"json\"}");
    return;
  }
  const float kp = doc["kp"] | settings.kp;
  const float ki = doc["ki"] | settings.ki;
  const float kd = doc["kd"] | settings.kd;
  if (kp < 0 || kp > 50 || ki < 0 || ki > 2 || kd < 0 || kd > 100) {
    server.send(400, "application/json", "{\"error\":\"range\"}");
    return;
  }
  settings.kp = kp;
  settings.ki = ki;
  settings.kd = kd;
  settingsSave();
  logEvent("PID updated kp=%.2f ki=%.3f kd=%.2f", kp, ki, kd);
  server.send(200, "application/json", "{\"ok\":true}");
}

static void handleCal() {
  StaticJsonDocument<192> doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"error\":\"json\"}");
    return;
  }
  const float c = doc["chamber"] | settings.offChamber;
  const float l = doc["limit"] | settings.offLimit;
  const float a = doc["ambient"] | settings.offAmbient;
  if (fabsf(c) > 10 || fabsf(l) > 10 || fabsf(a) > 10) {
    server.send(400, "application/json", "{\"error\":\"range\"}");
    return;
  }
  settings.offChamber = c;
  settings.offLimit = l;
  settings.offAmbient = a;
  settingsSave();
  logEvent("Calibration saved %.1f/%.1f/%.1f", c, l, a);
  server.send(200, "application/json", "{\"ok\":true}");
}

// ---------------------------------------------------------------------------
// setup / loop
// ---------------------------------------------------------------------------
void webuiBegin() {
  WiFi.persistent(false);
  WiFi.mode(WIFI_AP_STA);
  WiFi.setHostname(WIFI_HOSTNAME);

  if (strlen(settings.wifiSsid) > 0) {
    Serial.printf("[wifi] connecting to '%s'\n", settings.wifiSsid);
    WiFi.begin(settings.wifiSsid, settings.wifiPass);
    const uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 8000UL) {
      delay(100);
    }
  }

  WiFi.softAP(WIFI_AP_SSID, WIFI_AP_PASS);
  Serial.printf("[wifi] STA %s  AP %s\n", webuiIp(), webuiApIp());

  MDNS.begin(WIFI_HOSTNAME);
  MDNS.addService("http", "tcp", 80);

  ArduinoOTA.setHostname(WIFI_HOSTNAME);
  ArduinoOTA.setPassword(OTA_PASSWORD);
  ArduinoOTA.onStart([]() {
    // A full OTA can take longer than the 30 s task watchdog; pause it.
    esp_task_wdt_delete(NULL);
    logEvent("OTA update started");
    Serial.println("[ota] start");
  });
  ArduinoOTA.onEnd([]() {
    esp_task_wdt_add(NULL);
    Serial.println("[ota] done");
  });
  ArduinoOTA.onError([](ota_error_t e) {
    esp_task_wdt_add(NULL);
    Serial.printf("[ota] error %u\n", (unsigned)e);
  });
  ArduinoOTA.begin();

  server.on("/", HTTP_GET, []() {
    server.sendHeader("Cache-Control", "no-store");
    server.send_P(200, "text/html", INDEX_HTML);
  });
  server.on("/api/status", HTTP_GET, handleStatus);
  server.on("/api/events", HTTP_GET, handleEvents);
  server.on("/api/start", HTTP_POST, handleStart);
  server.on("/api/stop", HTTP_POST, handleStop);
  server.on("/api/reset", HTTP_POST, handleReset);
  server.on("/api/ack", HTTP_POST, handleAck);
  server.on("/api/trim", HTTP_POST, handleTrim);
  server.on("/api/config", HTTP_POST, handleConfig);
  server.on("/api/pid", HTTP_POST, handlePid);
  server.on("/api/cal", HTTP_POST, handleCal);
  server.onNotFound([]() {
    server.send(404, "application/json", "{\"error\":\"not found\"}");
  });
  server.begin();

  logEvent("Web UI http://%s/  AP http://%s/", webuiIp(), webuiApIp());
}

void webuiLoop() {
  server.handleClient();
  ArduinoOTA.handle();
  if (rebootAt != 0 && millis() > rebootAt) {
    delay(50);
    ESP.restart();
  }
}
