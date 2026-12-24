-- run_fpm.lua: plays a vector of vectors/phases_basic.json through the REAL script FuelPhaseMonitor.lua (version 0.4.0) and lets the script write its CSV.
--
-- UNTESTED: written without a Lua interpreter at hand (the machine of the author has none). Target: stock Lua 5.1 (what FlyWithLua embeds), also fine on 5.2+.
--
-- Usage:   lua run_fpm.lua <FuelPhaseMonitor.lua> <phases_basic.json> <vector name> <work dir>
-- The work dir must contain an `Output` folder (the script writes to SYSTEM_DIRECTORY .. "/Output/"; this harness tries to create it with `mkdir`, best effort).
-- The CSV of the script is FuelPhaseMonitor_v0.4_YYYY-MM.csv in <work dir>/Output; the harness prints it on standard output at the end.
-- The vector is read from the JSON file by the small decoder below (no library needed). The script file is loaded as it is, never edited and never copied.
--
-- What is stubbed: the FlyWithLua / X-Plane globals the script uses (dataref, XPLMFindDataRef, logMsg, create_command, add_macro, do_every_frame, do_every_draw,
-- do_on_exit, SYSTEM_DIRECTORY, XPLANE_VERSION, PLANE_ICAO, PLANE_TAILNUMBER, AIRCRAFT_FILENAME) and os.time / os.date (the wall clock of the vector, 1 s per
-- frame, as the Python player does). Every dataref the script binds reads the current RAW sample of the vector through a metatable on _G (the script reads
-- `_G[binding]`). An array dataref whose key is absent from the raw sample is "not available" (XPLMFindDataRef answers nil), as a MSFS pilot's X-Plane would not
-- have throttle_used_ratio.

local script_path, vector_path, vector_name, work_dir = arg[1], arg[2], arg[3], arg[4]
if not (script_path and vector_path and vector_name and work_dir) then
    io.stderr:write("usage: lua run_fpm.lua <FuelPhaseMonitor.lua> <phases_basic.json> <vector name> <work dir>\n")
    os.exit(2)
end

-- ------------------------------------------------------------------------------------------------ a small JSON decoder
local function utf8_char(code)
    if code < 0x80 then return string.char(code) end
    if code < 0x800 then return string.char(0xC0 + math.floor(code / 64), 0x80 + code % 64) end
    return string.char(0xE0 + math.floor(code / 4096), 0x80 + math.floor(code / 64) % 64, 0x80 + code % 64)
end

local function json_decode(s)
    local pos = 1
    local value
    local escapes = {['"'] = '"', ['\\'] = '\\', ['/'] = '/', b = '\b', f = '\f', n = '\n', r = '\r', t = '\t'}
    local function skip() pos = s:find("%S", pos) or (#s + 1) end
    local function read_string()
        local out = {}
        pos = pos + 1                                   -- the opening quote
        while true do
            local c = s:sub(pos, pos)
            if c == "" then error("JSON: unterminated string") end
            if c == '"' then pos = pos + 1; break end
            if c == "\\" then
                local n = s:sub(pos + 1, pos + 1)
                if n == "u" then
                    out[#out + 1] = utf8_char(tonumber(s:sub(pos + 2, pos + 5), 16))
                    pos = pos + 6
                else
                    out[#out + 1] = escapes[n] or error("JSON: bad escape \\" .. n)
                    pos = pos + 2
                end
            else
                out[#out + 1] = c
                pos = pos + 1
            end
        end
        return table.concat(out)
    end
    function value()
        skip()
        local c = s:sub(pos, pos)
        if c == "{" then
            local t = {}
            pos = pos + 1
            skip()
            if s:sub(pos, pos) == "}" then pos = pos + 1; return t end
            while true do
                skip()
                local k = read_string()
                skip()
                if s:sub(pos, pos) ~= ":" then error("JSON: ':' expected at " .. pos) end
                pos = pos + 1
                t[k] = value()                          -- a null value is not stored
                skip()
                local d = s:sub(pos, pos)
                pos = pos + 1
                if d == "}" then return t end
                if d ~= "," then error("JSON: ',' or '}' expected at " .. (pos - 1)) end
            end
        elseif c == "[" then
            local t = {}
            pos = pos + 1
            skip()
            if s:sub(pos, pos) == "]" then pos = pos + 1; return t end
            while true do
                t[#t + 1] = value()                     -- arrays hold no null in the vectors
                skip()
                local d = s:sub(pos, pos)
                pos = pos + 1
                if d == "]" then return t end
                if d ~= "," then error("JSON: ',' or ']' expected at " .. (pos - 1)) end
            end
        elseif c == '"' then
            return read_string()
        elseif s:sub(pos, pos + 3) == "true" then
            pos = pos + 4
            return true
        elseif s:sub(pos, pos + 4) == "false" then
            pos = pos + 5
            return false
        elseif s:sub(pos, pos + 3) == "null" then
            pos = pos + 4
            return nil
        end
        local num = s:match("^[-+0-9.eE]+", pos)
        if not num then error("JSON: unexpected character at " .. pos) end
        pos = pos + #num
        return tonumber(num)
    end
    return value()
end

local function read_file(path)
    local f = assert(io.open(path, "rb"))
    local text = f:read("*a")
    f:close()
    return text
end

-- ------------------------------------------------------------------------------------------------ the vector, as frames
local doc = json_decode(read_file(vector_path))
local vector
for _, v in ipairs(doc.vectors) do if v.name == vector_name then vector = v end end
if not vector then error("no vector named " .. vector_name) end

local function merged(...)
    local out = {}
    for _, t in ipairs({...}) do for k, v in pairs(t) do out[k] = v end end
    return out
end

local frames, idx, jump = {}, 0, 0
for _, step in ipairs(vector.steps) do
    if step.command then
        frames[#frames + 1] = {kind = "command", name = step.command, wall = doc.wall_start + math.max(idx - 1, 0)}
    else
        jump = jump + (step.clock_jump or 0)
        for _ = 1, step.n do
            local raw = merged(doc.base, vector.base or {}, step.raw or {})
            raw.clock = doc.clock_start + idx + jump
            frames[#frames + 1] = {kind = "sample", raw = raw, wall = doc.wall_start + idx}
            idx = idx + 1
        end
    end
end

-- ------------------------------------------------------------------------------------------------ stubs of FlyWithLua / X-Plane
local raw, current_wall = nil, doc.wall_start
local first_raw
for _, f in ipairs(frames) do if f.kind == "sample" then first_raw = f.raw; break end end
raw = first_raw                                          -- array datarefs are bound at load: availability follows the first sample

local scalar_keys = {
    ["sim/flightmodel/position/latitude"] = "lat",
    ["sim/flightmodel/position/longitude"] = "lon",
    ["sim/flightmodel/position/elevation"] = "msl_m",
    ["sim/flightmodel/position/y_agl"] = "agl_m",
    ["sim/flightmodel2/position/pressure_altitude"] = "pressure_ft",
    ["sim/flightmodel/position/groundspeed"] = "gs_mps",
    ["sim/flightmodel/position/true_airspeed"] = "tas_mps",
    ["sim/flightmodel/position/indicated_airspeed"] = "ias",
    ["sim/flightmodel/position/vh_ind_fpm"] = "vs",
    ["sim/flightmodel/failures/onground_any"] = "on_ground",
    ["sim/time/total_flight_time_sec"] = "clock",
    ["sim/time/paused"] = "paused",
    ["sim/time/is_in_replay"] = "replay",
    ["sim/aircraft/engine/acf_num_engines"] = "engine_count",
    ["sim/cockpit2/controls/gear_handle_down"] = "gear",
    ["sim/cockpit2/controls/flap_handle_request_ratio"] = "flaps",
    ["sim/flightmodel/weight/m_fuel_total"] = "tank",
}
local array_keys = {
    ["sim/flightmodel/engine/ENGN_FF_"] = "ff",
    ["sim/cockpit2/engine/indicators/engine_speed_rpm"] = "rpm",
    ["sim/cockpit2/engine/actuators/throttle_ratio"] = "throttle",
    ["sim/flightmodel2/engines/throttle_used_ratio"] = "used",
    ["sim/flightmodel/engine/ENGN_N1_"] = "n1",
    ["sim/cockpit2/engine/indicators/N2_percent"] = "n2",
    ["sim/cockpit2/engine/actuators/mixture_ratio"] = "mixture",
    ["sim/flightmodel/engine/ENGN_running"] = "running",
    ["sim/aircraft/prop/acf_en_type"] = "etype",
}

local bindings = {}
function XPLMFindDataRef(path)
    if scalar_keys[path] then return 1 end
    local key = array_keys[path]
    if key and raw and type(raw[key]) == "table" then return 1 end
    return nil                                           -- unknown or absent (e.g. the RVD paths, or throttle_used_ratio for a vector that has none)
end
function dataref(name, path, mode, index)
    bindings[name] = {key = scalar_keys[path] or array_keys[path], index = index}
end
setmetatable(_G, {__index = function(_, k)
    local b = bindings[k]
    if not b or not raw or not b.key then return nil end
    local v = raw[b.key]
    if b.index ~= nil then
        if type(v) ~= "table" then return nil end
        return v[b.index + 1]                            -- the script binds array entries with 0-based indices
    end
    return v
end})

function logMsg(text) io.stderr:write(tostring(text), "\n") end
function create_command() end
function add_macro() end
function do_every_frame() end
function do_every_draw() end
function do_on_exit() end
function draw_string() end
SCREEN_HEIGHT = 1080
XPLANE_VERSION = 12000
SYSTEM_DIRECTORY = work_dir

local real_time, real_date = os.time, os.date
os.time = function(t) if t then return real_time(t) end return current_wall end
os.date = function(format, t) return real_date(format, t or current_wall) end

os.execute('mkdir "' .. work_dir .. '/Output" 2>NUL || mkdir -p "' .. work_dir .. '/Output" 2>/dev/null')   -- best effort, either platform

-- ------------------------------------------------------------------------------------------------ load the REAL script and play
dofile(script_path)                                      -- defines FPM_sample, FPM_flush, FPM_set_phase, FPM_auto_phase, FPM_new_flight (globals)

for _, f in ipairs(frames) do
    current_wall = f.wall
    if f.kind == "sample" then
        raw = f.raw
        PLANE_ICAO, PLANE_TAILNUMBER, AIRCRAFT_FILENAME = raw.icao, raw.tail, raw.file
        FPM_sample()
    elseif f.name == "flush" then
        FPM_flush()
    elseif f.name == "auto_phase" then
        FPM_auto_phase()
    elseif f.name == "new_flight" then
        FPM_new_flight()
    elseif f.name:sub(1, 10) == "set_phase:" then
        FPM_set_phase(f.name:sub(11))
    else
        error("unknown command " .. f.name)
    end
end

local csv_path = work_dir .. "/Output/FuelPhaseMonitor_v0.4_" .. real_date("!%Y-%m", doc.wall_start) .. ".csv"
local f = io.open(csv_path, "rb")
if f then
    io.write(f:read("*a"))
    f:close()
else
    io.stderr:write("no CSV written: " .. csv_path .. "\n")
    os.exit(1)
end
