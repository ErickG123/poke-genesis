-- mGBA Lua socket bridge, generated for one local PokéGenesis session.
-- It only exposes frame, input and savestate operations; no memory API calls.
local HOST = "127.0.0.1"
local PORT = __PORT__
local FRAME_PATH = __FRAME_PATH__
local STATE_PATH = __STATE_PATH__
local ROLLBACK_BETWEEN_CALLS = __ROLLBACK_BETWEEN_CALLS__
local PROTOCOL_VERSION = 1

local client, connect_error = socket.connect(HOST, PORT)
if not client then
    error("PokéGenesis bridge could not connect: " .. tostring(connect_error))
end

local alive = true
local pending = nil
local input_buffer = ""
local has_stable_state = false

local function load_stable_state()
    if not ROLLBACK_BETWEEN_CALLS or not has_stable_state then return true end
    return emu:loadStateFile(STATE_PATH)
end

local function save_stable_state()
    if not ROLLBACK_BETWEEN_CALLS then return true end
    local ok = emu:saveStateFile(STATE_PATH)
    if ok then has_stable_state = true end
    return ok
end

local function send_line(line)
    if alive then
        client:send(line .. "\n")
    end
end

send_line(string.format("HELLO\t%d\t%s\t%d", PROTOCOL_VERSION, emu:getGameCode(), emu:currentFrame()))

client:add("received", function()
    local data, receive_error = client:receive(4096)
    if not data then
        if receive_error ~= socket.ERRORS.AGAIN then alive = false end
        return
    end
    input_buffer = input_buffer .. data
    while true do
        local newline = input_buffer:find("\n", 1, true)
        if not newline then break end
        local command = input_buffer:sub(1, newline - 1)
        input_buffer = input_buffer:sub(newline + 1)
        local verb, a, b, c = command:match("^(%S+)%s*(%S*)%s*(%S*)%s*(%S*)")
        if verb == "STEP" then
            local mask, count = tonumber(a), tonumber(b)
            if pending or not mask or not count or mask < 0 or mask > 1023 or count < 1 or count > 60000 then
                send_line("ERROR\tBAD_STEP")
            elseif not load_stable_state() then
                send_line("ERROR\tSTATE_RESTORE")
            else
                emu:setKeys(mask)
                local start_frame = emu:currentFrame()
                pending = { kind = "STEP", start_frame = start_frame, target = start_frame + count }
            end
        elseif verb == "STEP_SEQUENCE" then
            local neutral, mask, count = tonumber(a), tonumber(b), tonumber(c)
            if pending or not neutral or not mask or not count or neutral < 1 or neutral > 60000
                or mask < 0 or mask > 1023 or count < 1 or count > 60000 then
                send_line("ERROR\tBAD_STEP_SEQUENCE")
            elseif not load_stable_state() then
                send_line("ERROR\tSTATE_RESTORE")
            else
                emu:setKeys(0)
                local start_frame = emu:currentFrame()
                pending = {
                    kind = "STEP_SEQUENCE", neutral_target = start_frame + neutral,
                    mask = mask, count = count, started = false,
                }
            end
        elseif verb == "STEP_AT" then
            local target, mask, count = tonumber(a), tonumber(b), tonumber(c)
            if pending or not target or target < 0 or not mask or mask < 0 or mask > 1023
                or not count or count < 1 or count > 60000 then
                send_line("ERROR\tBAD_STEP_AT")
            elseif not load_stable_state() then
                send_line("ERROR\tSTATE_RESTORE")
            elseif emu:currentFrame() > target then
                send_line(string.format("ERROR\tLATE_STEP_AT\t%d\t%d", target, emu:currentFrame()))
            else
                emu:setKeys(0)
                pending = {
                    kind = "STEP_AT", start_target = target,
                    mask = mask, count = count, started = false,
                }
            end
        elseif verb == "CAPTURE" then
            if pending then send_line("ERROR\tBUSY")
            elseif not load_stable_state() then send_line("ERROR\tSTATE_RESTORE")
            else pending = { kind = "CAPTURE", target = emu:currentFrame() } end
        elseif verb == "RESET" then
            emu:setKeys(0)
            emu:reset()
            local ok = save_stable_state()
            send_line(string.format("%s\tRESET\t%d", ok and "OK" or "ERROR", emu:currentFrame()))
        elseif verb == "SAVE" then
            emu:setKeys(0)
            local ok = load_stable_state()
            if ok then
                emu:setKeys(0)
                ok = emu:saveStateFile(STATE_PATH)
            end
            if ok then has_stable_state = true end
            if ok then
                local capture_ok = pcall(function() emu:screenshot(FRAME_PATH) end)
                ok = capture_ok
            end
            send_line(string.format("%s\tSAVE\t%d", ok and "OK" or "ERROR", emu:currentFrame()))
        elseif verb == "RESTORE" then
            emu:setKeys(0)
            local ok = emu:loadStateFile(STATE_PATH)
            if ok then has_stable_state = true end
            if ok then
                local capture_ok = pcall(function() emu:screenshot(FRAME_PATH) end)
                ok = capture_ok
            end
            send_line(string.format("%s\tRESTORE\t%d", ok and "OK" or "ERROR", emu:currentFrame()))
        elseif verb == "HEALTH" then
            send_line(string.format("OK\tHEALTH\t%d\t%s", emu:currentFrame(), emu:getGameCode()))
        elseif verb == "RELEASE" then
            emu:setKeys(0)
            send_line(string.format("OK\tRELEASE\t%d", emu:currentFrame()))
        else
            send_line("ERROR\tUNKNOWN_COMMAND")
        end
    end
end)

client:add("error", function()
    alive = false
    emu:setKeys(0)
end)

callbacks:add("frame", function()
    if not alive then
        emu:setKeys(0)
        return
    end
    client:poll()
    if pending and pending.kind == "STEP_SEQUENCE" and not pending.started
        and emu:currentFrame() >= pending.neutral_target then
        pending.started = true
        pending.start_frame = emu:currentFrame()
        pending.target = pending.start_frame + pending.count
        emu:setKeys(pending.mask)
    end
    if pending and pending.kind == "STEP_AT" and not pending.started
        and emu:currentFrame() >= pending.start_target then
        pending.started = true
        pending.start_frame = emu:currentFrame()
        pending.target = pending.start_frame + pending.count
        emu:setKeys(pending.mask)
    end
    if pending and pending.target and emu:currentFrame() >= pending.target then
        local operation = pending.kind
        local start_frame = pending.start_frame or emu:currentFrame()
        pending = nil
        emu:setKeys(0)
        local ok, message = pcall(function() emu:screenshot(FRAME_PATH) end)
        local saved = true
        if operation == "STEP" or operation == "STEP_SEQUENCE" or operation == "STEP_AT" then
            saved = save_stable_state()
        end
        if not saved then
            send_line("ERROR\tSTATE_SAVE")
        elseif not ok then
            send_line("ERROR\tCAPTURE")
        else
            if operation == "STEP" or operation == "STEP_SEQUENCE" or operation == "STEP_AT" then
                send_line(string.format("OK\t%s\t%d\t%d", operation, start_frame, emu:currentFrame()))
            else
                send_line(string.format("OK\t%s\t%d", operation, emu:currentFrame()))
            end
        end
    end
end)
