-- Fuel Phase Monitor 0.4.0 | SO Group Virtual - Gaetan Ryckeboer
-- X-Plane 11/12 + FlyWithLua NG. All datarefs are READ ONLY.
-- Sample in simulated time, aggregate in memory, append one CSV row / 15 s.
-- Keep dataref() binding mode: do not introduce dataref_table() here.

local VERSION = "0.4.0"
local SAMPLE_SEC, WINDOW_SEC, MAX_GAP_SEC = 1, 15, 3
local MAX_ENGINES = (tonumber(XPLANE_VERSION) or 12000) >= 12000 and 16 or 8
local FT_PER_M, KT_PER_MPS = 3.280839895, 1.943844492
local PHASES = {"STBY", "TAXI", "TAKEOFF", "CLIMB", "CRUISE", "DESCENT", "APPROACH", "LANDING"}
local output_dir = SYSTEM_DIRECTORY .. "/Output/"
local last_error, show_overlay, forced_phase = nil, true, nil

local function finite(v)
    v = tonumber(v)
    if v and v == v and v > -math.huge and v < math.huge then return v end
end
local function available(path)
    local r = XPLMFindDataRef(path)
    return r ~= nil and r ~= false and r ~= 0
end
local function bind(name, path, index)
    if not available(path) then
        logMsg("FuelPhaseMonitor: optional dataref unavailable: " .. path)
        return nil
    end
    dataref(name, path, "readonly", index)
    return name
end
local function bind_array(name, path, count)
    local a = {}
    if not available(path) then return a end
    for i = 0, (count or MAX_ENGINES) - 1 do
        a[i + 1] = bind(name .. i, path, i)
    end
    return a
end
local function value(binding) return binding and finite(_G[binding]) or nil end
local function av(a, i) return value(a[i]) end
local scalar = {}
local scalar_paths = {
    lat = "sim/flightmodel/position/latitude",
    lon = "sim/flightmodel/position/longitude",
    msl_m = "sim/flightmodel/position/elevation",
    agl_m = "sim/flightmodel/position/y_agl",
    pressure_ft = "sim/flightmodel2/position/pressure_altitude",
    gs_mps = "sim/flightmodel/position/groundspeed",
    tas_mps = "sim/flightmodel/position/true_airspeed",
    ias = "sim/flightmodel/position/indicated_airspeed",
    vs = "sim/flightmodel/position/vh_ind_fpm",
    on_ground = "sim/flightmodel/failures/onground_any",
    clock = "sim/time/total_flight_time_sec",
    paused = "sim/time/paused",
    replay = "sim/time/is_in_replay",
    engine_count = "sim/aircraft/engine/acf_num_engines",
    gear = "sim/cockpit2/controls/gear_handle_down",
    flaps = "sim/cockpit2/controls/flap_handle_request_ratio",
    tank = "sim/flightmodel/weight/m_fuel_total"
}
for k, path in pairs(scalar_paths) do scalar[k] = bind("fpm4_" .. k, path) end
local arrays = {
    ff = bind_array("fpm4_ff_", "sim/flightmodel/engine/ENGN_FF_"),
    rpm = bind_array("fpm4_rpm_", "sim/cockpit2/engine/indicators/engine_speed_rpm"),
    throttle = bind_array("fpm4_throttle_", "sim/cockpit2/engine/actuators/throttle_ratio"),
    used = bind_array("fpm4_used_", "sim/flightmodel2/engines/throttle_used_ratio"),
    n1 = bind_array("fpm4_n1_", "sim/flightmodel/engine/ENGN_N1_"),
    n2 = bind_array("fpm4_n2_", "sim/cockpit2/engine/indicators/N2_percent"),
    mixture = bind_array("fpm4_mix_", "sim/cockpit2/engine/actuators/mixture_ratio"),
    running = bind_array("fpm4_running_", "sim/flightmodel/engine/ENGN_running"),
    type = bind_array("fpm4_type_", "sim/aircraft/prop/acf_en_type")
}
local rvd_rpm, rvd_throttle = {}, {}
local function aircraft()
    local icao = type(PLANE_ICAO) == "string" and PLANE_ICAO ~= "" and PLANE_ICAO or "UNKNOWN"
    local tail = type(PLANE_TAILNUMBER) == "string" and PLANE_TAILNUMBER or ""
    local file = type(AIRCRAFT_FILENAME) == "string" and AIRCRAFT_FILENAME or "Aircraft"
    return icao, tail, file, icao .. "|" .. tail .. "|" .. file
end
local function bounded(v, lo, hi)
    if v and v >= lo and v <= hi then return v end
end
local function avg(a, n)
    local sum, count = 0, 0
    for i = 1, n do if a[i] ~= nil then sum, count = sum + a[i], count + 1 end end
    return count > 0 and sum / count or nil, count
end
local function read_sample(clock)
    local s = {t = clock, wall = os.time(), engines = {}, metrics = {}, flags = {}}
    s.icao, s.tail, s.file, s.key = aircraft()
    s.n = math.max(0, math.min(MAX_ENGINES, math.floor(value(scalar.engine_count) or 0)))
    local rvd = s.icao == "S210" and s.n == 2 and string.find(string.lower(s.file), "caravelle", 1, true)
    -- These are the values used by the installed RVD Caravelle's instruments.
    -- Retry on later samples if XLua has not created them when FWL is loaded.
    if rvd and not rvd_rpm[1] and available("RVD/S210/EngineRPM") then
        rvd_rpm = bind_array("fpm4_rvd_rpm_", "RVD/S210/EngineRPM", 2)
    end
    if rvd and not rvd_throttle[1] and available("RVD/S210/ThrottleLever") then
        rvd_throttle = bind_array("fpm4_rvd_throttle_", "RVD/S210/ThrottleLever", 2)
    end
    s.profile = rvd and "RVD_S210" or "STANDARD"
    local custom_rpm, custom_throttle = rvd and rvd_rpm[1] ~= nil, rvd and rvd_throttle[1] ~= nil
    s.rpm_source = custom_rpm and "RVD/S210/EngineRPM" or "sim/cockpit2/engine/indicators/engine_speed_rpm"
    s.throttle_source = custom_throttle and "RVD/S210/ThrottleLever" or "sim/cockpit2/engine/actuators/throttle_ratio"
    local ff_total, ff_count, running = 0, 0, false
    local lists = {rpm = {}, throttle = {}, used = {}, n1 = {}, n2 = {}, mixture = {}}
    for i = 1, s.n do
        local e = {}
        e.ff = bounded(av(arrays.ff, i), 0, 100)
        if e.ff then ff_total, ff_count = ff_total + e.ff, ff_count + 1 end
        e.rpm = bounded(av(custom_rpm and rvd_rpm or arrays.rpm, i), 0, 200000)
        local throttle = bounded(av(custom_throttle and rvd_throttle or arrays.throttle, i), -1, 2)
        e.throttle = throttle and throttle * 100 or nil
        local used = bounded(av(arrays.used, i), -1, 2)
        e.used = used and used * 100 or nil
        e.n1, e.n2 = bounded(av(arrays.n1, i), 0, 200), bounded(av(arrays.n2, i), 0, 200)
        local etype = av(arrays.type, i)
        -- Jets' mixture_ratio is generally a cutoff switch, not mixture richness.
        if etype == 0 or etype == 1 then
            local mixture = bounded(av(arrays.mixture, i), 0, 1)
            e.mixture = mixture and mixture * 100 or nil
        end
        if av(arrays.running, i) == 1 or (e.ff and e.ff > 0.00001) then running = true end
        s.engines[i] = e
        for k, a in pairs(lists) do a[i] = e[k] end
    end
    for k, a in pairs(lists) do
        local m, count = avg(a, s.n)
        s.metrics[k] = m
        if k ~= "mixture" and count < s.n then s.flags[k .. "_partial"] = true end
    end
    -- A missing engine's flow must not silently become a measured zero.
    s.metrics.ff = s.n > 0 and ff_count == s.n and ff_total * 3600 or nil
    s.running = running
    s.lat, s.lon = bounded(value(scalar.lat), -90, 90), bounded(value(scalar.lon), -180, 180)
    s.ground = value(scalar.on_ground) == 1
    s.gear, s.flaps = value(scalar.gear), value(scalar.flaps)
    local m = s.metrics
    local gs, tas, msl, agl = value(scalar.gs_mps), value(scalar.tas_mps), value(scalar.msl_m), value(scalar.agl_m)
    m.gs, m.tas = gs and gs * KT_PER_MPS or nil, tas and tas * KT_PER_MPS or nil
    m.msl, m.agl = msl and msl * FT_PER_M or nil, agl and agl * FT_PER_M or nil
    m.pressure, m.ias, m.vs = value(scalar.pressure_ft), value(scalar.ias), value(scalar.vs)
    s.tank = value(scalar.tank)
    return s
end

local METRIC_COLUMNS = {
    {"ff", "fuel_flow_kg_h", 1, true}, {"gs", "groundspeed_kt", 1},
    {"ias", "ias_kt", 1}, {"tas", "tas_kt", 1},
    {"msl", "altitude_msl_ft", 0, true}, {"pressure", "pressure_altitude_ft", 0},
    {"agl", "agl_ft", 0, true}, {"vs", "vertical_speed_fpm", 0},
    {"rpm", "engine_rpm", 0, true}, {"throttle", "throttle_pct", 1, true},
    {"used", "throttle_used_pct", 1}, {"n1", "n1_pct", 1},
    {"n2", "n2_pct", 1}, {"mixture", "mixture_pct", 1}
}
local ENGINE_COLUMNS = {
    {"rpm", "engine_rpm", 0}, {"throttle", "engine_throttle_pct", 1},
    {"used", "engine_throttle_used_pct", 1}, {"ff", "engine_fuel_flow_kg_h", 1},
    {"n1", "engine_n1_pct", 1}, {"n2", "engine_n2_pct", 1},
    {"mixture", "engine_mixture_pct", 1}
}
local header = {"schema_version", "flight_id", "window", "phase", "phase_source", "aircraft_icao", "aircraft_file", "registration", "engine_count", "engine_profile", "rpm_source", "throttle_source", "start_utc", "end_utc", "start_sim_sec", "end_sim_sec", "duration_sec", "sample_count", "fuel_kg", "tank_delta_kg", "fuel_coverage_pct"}
for _, spec in ipairs(METRIC_COLUMNS) do
    header[#header + 1] = "mean_" .. spec[2]
    if spec[4] then
        for _, prefix in ipairs({"min_", "max_", "sd_"}) do header[#header + 1] = prefix .. spec[2] end
    end
end
for _, name in ipairs({"start_altitude_msl_ft", "end_altitude_msl_ft", "start_lat", "start_lon", "end_lat", "end_lon"}) do header[#header + 1] = name end
for _, spec in ipairs(ENGINE_COLUMNS) do header[#header + 1] = spec[2] end
header[#header + 1], header[#header + 2] = "quality_flags", "end_reason"
local HEADER = table.concat(header, ",") .. "\n"
local function fmt(v, digits)
    if finite(v) == nil then return "" end
    return string.format("%." .. tostring(digits or 1) .. "f", v)
end
local function csv(v)
    local str = tostring(v == nil and "" or v)
    if string.find(str, '[,\n\r"]') then return '"' .. string.gsub(str, '"', '""') .. '"' end
    return str
end
local function stat_add(st, a, b, dt)
    if a == nil or b == nil then return st end
    st = st or {w = 0, mean = 0, m2 = 0, lo = a, hi = a}
    local x = (a + b) / 2
    local delta, w = x - st.mean, st.w + dt
    st.mean = st.mean + delta * dt / w
    -- Exact first and second moments for linear interpolation over the interval.
    st.m2 = st.m2 + delta * delta * st.w * dt / w + (b - a) ^ 2 * dt / 12
    st.w, st.lo, st.hi = w, math.min(st.lo, a, b), math.max(st.hi, a, b)
    return st
end

local window, previous, phase, vs_filtered, pending = nil, nil, nil, nil, {}
local pending_phase, pending_seconds, takeoff_start = nil, 0, nil
local flight_id, flight_serial, window_serial, off_seconds = nil, 0, 0, 0
local disk_rows, disk_bytes, written_seconds, last_path = 0, 0, 0, ""
local carry_flags, failed_windows, retry_wall = {}, {}, -1
local function append_window(w, reason)
    if not w or w.seconds <= 0 then return true end
    local first, last, fields = w.first, w.last, {}
    local ff = w.stats.ff
    if not ff or ff.w < w.seconds - 0.01 then w.flags.fuel_missing = true end
    if not w.stats.rpm then w.flags.rpm_missing = true end
    if not w.stats.throttle then w.flags.throttle_missing = true end
    if not w.stats.msl then w.flags.altitude_missing = true end
    local flags = {}
    for k in pairs(w.flags) do flags[#flags + 1] = k end
    table.sort(flags)
    local function push(v) fields[#fields + 1] = v == nil and "" or v end
    for _, v in ipairs({VERSION, w.flight, w.serial, w.phase, w.mode, first.icao, first.file, first.tail, first.n, first.profile, first.rpm_source, first.throttle_source}) do push(v) end
    push(os.date("!%Y-%m-%dT%H:%M:%SZ", first.wall)); push(os.date("!%Y-%m-%dT%H:%M:%SZ", last.wall))
    push(fmt(first.t, 2)); push(fmt(last.t, 2)); push(fmt(w.seconds, 2)); push(w.samples)
    push(ff and fmt(ff.mean * ff.w / 3600, 4) or "")
    push(first.tank and last.tank and fmt(first.tank - last.tank, 3) or "")
    push(fmt(ff and ff.w / w.seconds * 100 or 0, 1))
    for _, spec in ipairs(METRIC_COLUMNS) do
        local st = w.stats[spec[1]]
        push(st and fmt(st.mean, spec[3]) or "")
        if spec[4] then
            push(st and fmt(st.lo, spec[3]) or ""); push(st and fmt(st.hi, spec[3]) or "")
            push(st and fmt(math.sqrt(math.max(0, st.m2 / st.w)), spec[3]) or "")
        end
    end
    push(fmt(first.metrics.msl, 0)); push(fmt(last.metrics.msl, 0))
    push(fmt(first.lat, 6)); push(fmt(first.lon, 6)); push(fmt(last.lat, 6)); push(fmt(last.lon, 6))
    for _, spec in ipairs(ENGINE_COLUMNS) do
        local packed = {}
        for i = 1, first.n do
            local st = w.engines[i] and w.engines[i][spec[1]]
            packed[i] = st and fmt(st.mean * (spec[1] == "ff" and 3600 or 1), spec[3]) or ""
        end
        push(table.concat(packed, ";"))
    end
    push(table.concat(flags, ";")); push(reason)
    for i, v in ipairs(fields) do fields[i] = csv(v) end
    local line = table.concat(fields, ",") .. "\n"
    local path = output_dir .. "FuelPhaseMonitor_v0.4_" .. os.date("!%Y-%m", first.wall) .. ".csv"
    local f, err = io.open(path, "a+")
    if f then
        if f:seek("end") == 0 then
            local ok; ok, err = f:write(HEADER)
            if not ok then f:close(); f = nil end
        else
            f:seek("set", 0)
            local existing = f:read("*l")
            if existing ~= string.sub(HEADER, 1, -2) then
                f:close(); f, err = nil, "CSV header mismatch: " .. path
            else f:seek("end") end
        end
    end
    local ok
    if f then ok, err = f:write(line); if ok then ok, err = f:flush() end; f:close() end
    if not ok then
        last_error = tostring(err or "cannot write CSV")
        logMsg("FuelPhaseMonitor WRITE ERROR: " .. last_error)
        return false
    end
    last_error, last_path = nil, path
    disk_rows, disk_bytes, written_seconds = disk_rows + 1, disk_bytes + #line, written_seconds + w.seconds
    return true
end
local function flush(reason)
    if window then
        if #failed_windows > 0 or not append_window(window, reason) then
            failed_windows[#failed_windows + 1] = {data = window, reason = reason}
        end
        window = nil
    end
end
local function new_flight()
    flight_serial, window_serial = flight_serial + 1, 0
    flight_id = os.date("!%Y%m%dT%H%M%SZ") .. "-" .. tostring(flight_serial)
end
local function commit(interval, target)
    local a, b, dt = interval.a, interval.b, interval.dt
    if not window then
        window_serial = window_serial + 1
        window = {first = a, last = b, seconds = 0, samples = 0, stats = {}, engines = {}, flags = carry_flags,
                  flight = flight_id, serial = window_serial, phase = target, mode = forced_phase and "MANUAL" or "AUTO"}
        carry_flags = {}
    end
    local w = window
    w.seconds, w.samples, w.last = w.seconds + dt, w.samples + 1, b
    for k in pairs(a.flags) do w.flags[k] = true end
    for k in pairs(b.flags) do w.flags[k] = true end
    for k in pairs(scalar_paths) do
        if k == "clock" and not scalar[k] then w.flags.clock_missing = true end
    end
    if a.profile == "RVD_S210" and a.rpm_source ~= "RVD/S210/EngineRPM" then w.flags.rvd_rpm_fallback = true end
    if a.profile == "RVD_S210" and a.throttle_source ~= "RVD/S210/ThrottleLever" then w.flags.rvd_throttle_fallback = true end
    for _, spec in ipairs(METRIC_COLUMNS) do
        local k = spec[1]
        w.stats[k] = stat_add(w.stats[k], a.metrics[k], b.metrics[k], dt)
        if k ~= "mixture" and (a.metrics[k] == nil or b.metrics[k] == nil) then w.flags[k .. "_missing"] = true end
    end
    for i = 1, a.n do
        w.engines[i] = w.engines[i] or {}
        for _, spec in ipairs(ENGINE_COLUMNS) do
            local k = spec[1]
            w.engines[i][k] = stat_add(w.engines[i][k], a.engines[i][k], b.engines[i][k], dt)
        end
    end
    if w.seconds >= WINDOW_SEC then flush("window") end
end
local function release_pending(target)
    for _, interval in ipairs(pending) do commit(interval, target) end
    pending, pending_phase, pending_seconds = {}, nil, 0
end
local function close_observations(reason)
    if #pending > 0 then release_pending(phase) end
    flush(reason)
end
local function candidate(s)
    if forced_phase then return forced_phase end
    local m, v = s.metrics, vs_filtered or s.metrics.vs or 0
    local gs, agl, throttle = m.gs or 0, m.agl, m.throttle or 0
    if s.ground then
        if (phase == "APPROACH" or phase == "DESCENT" or phase == "CRUISE" or phase == "CLIMB" or phase == "LANDING") and gs > 30 then return "LANDING" end
        if gs > 40 and throttle >= 65 then return "TAKEOFF" end
        return gs < 1.5 and "STBY" or "TAXI"
    end
    if phase == "TAKEOFF" and agl and agl < 400 and s.t - (takeoff_start or s.t) < 90 then return "TAKEOFF" end
    local configured = s.gear == 1 or (s.flaps and s.flaps > 0.1)
    if v > 400 then return "CLIMB" end
    if configured and agl and agl < 2500 and (v < -200 or phase == "APPROACH") then return "APPROACH" end
    if v < -400 then return "DESCENT" end
    if phase == "CLIMB" and v > 150 then return "CLIMB" end
    if phase == "DESCENT" and v < -150 then return "DESCENT" end
    -- Newly airborne aircraft must not become CRUISE during the VSI's spin-up.
    if (phase == "TAXI" or phase == "STBY") and agl and agl < 400 then return "CLIMB" end
    return "CRUISE"
end
local function process_interval(interval)
    local s, dt = interval.b, interval.dt
    local v = s.metrics.vs
    if v then vs_filtered = vs_filtered and vs_filtered + (1 - math.exp(-dt / 4)) * (v - vs_filtered) or v end
    local wanted = candidate(s)
    if not phase then
        phase = wanted
        if phase == "TAKEOFF" then takeoff_start = interval.a.t end
    end
    if wanted == phase then
        if #pending > 0 then release_pending(phase) end
        commit(interval, phase)
        return
    end
    if pending_phase ~= wanted then
        if #pending > 0 then release_pending(phase) end
        pending_phase, pending_seconds = wanted, 0
        flush("candidate")
    end
    pending[#pending + 1], pending_seconds = interval, pending_seconds + dt
    local hold = wanted == "TAKEOFF" and 2 or wanted == "LANDING" and 2 or 8
    if wanted == "CRUISE" then hold = 12 end
    if forced_phase then hold = 0 end
    if pending_seconds >= hold then
        flush("phase")
        phase = wanted
        if phase == "TAKEOFF" then takeoff_start = pending[1].a.t end
        release_pending(phase)
    end
end
local function moved(a, b, dt)
    if not a.lat or not b.lat or not a.lon or not b.lon then return false end
    local dlon = (b.lon - a.lon + 180) % 360 - 180
    local distance = math.sqrt(((b.lat - a.lat) * 111195) ^ 2 + (dlon * math.cos(b.lat * math.pi / 180) * 111195) ^ 2)
    return distance > math.max(5000, dt * 1200)
end

function FPM_sample()
    -- Keep the failed flush (at most two windows including a pending transition),
    -- retry at most once per wall second and stop ingesting until disk is writable.
    -- Never keep an unbounded backlog or pretend an unwritten row succeeded.
    if #failed_windows > 0 then
        local now = os.time()
        if now == retry_wall then return end
        retry_wall = now
        while #failed_windows > 0 do
            local item = failed_windows[1]
            if not append_window(item.data, item.reason) then return end
            table.remove(failed_windows, 1)
        end
        previous, carry_flags = nil, {after_write_error = true}
    end
    local clock = value(scalar.clock)
    if clock == nil then last_error = "Missing flight clock"; return end
    if value(scalar.paused) == 1 or value(scalar.replay) == 1 then
        if previous then close_observations(value(scalar.replay) == 1 and "replay" or "pause") end
        previous, vs_filtered = nil, nil
        return
    end
    if previous and clock >= previous.t and clock - previous.t < SAMPLE_SEC then return end
    local s = read_sample(clock)
    if not previous then
        previous = s
        return
    end
    local a, dt = previous, s.t - previous.t
    local new_context = a.key ~= s.key or dt < 0 or a.n ~= s.n or moved(a, s, dt)
    if new_context or dt > MAX_GAP_SEC or a.rpm_source ~= s.rpm_source or a.throttle_source ~= s.throttle_source then
        close_observations(new_context and "reset" or "gap")
        carry_flags = {after_gap = true}
        if new_context then flight_id, phase, takeoff_start = nil, nil, nil; forced_phase = nil end
        previous, vs_filtered = s, nil
        return
    end
    previous = s
    if dt <= 0 then return end
    local live = s.running or a.running or not s.ground
    if not live and not flight_id then return end
    if not flight_id then new_flight() end
    process_interval({a = a, b = s, dt = dt})
    off_seconds = (s.ground and not s.running and (s.metrics.gs or 0) < 1.5) and off_seconds + dt or 0
    if off_seconds >= 30 then
        close_observations("engines_off")
        flight_id, phase, takeoff_start, off_seconds = nil, nil, nil, 0
    end
end
function FPM_set_phase(name)
    local valid = false
    for _, p in ipairs(PHASES) do if p == name then valid = true end end
    if not valid then return end
    close_observations("manual")
    forced_phase, phase = name, name
    logMsg("FuelPhaseMonitor: manual phase " .. name)
end
function FPM_auto_phase()
    close_observations("auto")
    forced_phase, phase, vs_filtered = nil, nil, nil
end
function FPM_new_flight()
    close_observations("new_flight")
    flight_id, phase, previous, takeoff_start, off_seconds = nil, nil, nil, nil, 0
end
function FPM_flush() close_observations("manual_flush") end
function FPM_toggle_overlay() show_overlay = not show_overlay end
function FPM_shutdown() close_observations("shutdown") end
function FPM_draw_overlay()
    if not show_overlay then return end
    local m = previous and previous.metrics or {}
    local function display(v, d) return v ~= nil and fmt(v, d) or "N/A" end
    local text = "FPM " .. VERSION .. " | " .. (phase or "STBY") .. (forced_phase and " MANUAL" or " AUTO")
        .. " | " .. display(m.ff, 0) .. " kg/h | RPM " .. display(m.rpm, 0)
        .. " | lever " .. display(m.throttle, 1) .. "% | ALT " .. display(m.msl, 0) .. " ft"
    draw_string(24, SCREEN_HEIGHT - 34, text, 1, 1, 1)
    local detail = last_error and "CSV ERROR: " .. last_error or ("CSV " .. disk_rows .. " rows | " .. fmt(disk_bytes / 1024, 1) .. " KiB | " .. (previous and previous.profile or "STANDARD"))
    draw_string(24, SCREEN_HEIGHT - 52, detail, last_error and 1 or 0.6, last_error and 0.3 or 0.9, 0.6)
end
for _, p in ipairs(PHASES) do
    create_command("FuelPhaseMonitor/Phase/" .. p, "Fuel monitor: force " .. p, "FPM_set_phase('" .. p .. "')", "", "")
end
create_command("FuelPhaseMonitor/Phase/AUTO", "Fuel monitor: automatic phases", "FPM_auto_phase()", "", "")
create_command("FuelPhaseMonitor/Overlay/TOGGLE", "Fuel monitor: toggle overlay", "FPM_toggle_overlay()", "", "")
create_command("FuelPhaseMonitor/Flight/NEW", "Fuel monitor: start new flight", "FPM_new_flight()", "", "")
create_command("FuelPhaseMonitor/Log/FLUSH", "Fuel monitor: save current window", "FPM_flush()", "", "")
add_macro("Fuel monitor: show/hide status", "FPM_toggle_overlay()")
add_macro("Fuel monitor: save current window", "FPM_flush()")
add_macro("Fuel monitor: start new flight", "FPM_new_flight()")
do_every_frame("FPM_sample()")
do_every_draw("FPM_draw_overlay()")
do_on_exit("FPM_shutdown()")
logMsg("FuelPhaseMonitor " .. VERSION .. " loaded; 1 s samples / 15 s windows; CSV: " .. output_dir .. "FuelPhaseMonitor_v0.4_YYYY-MM.csv")
