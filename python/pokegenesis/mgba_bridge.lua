-- mGBA Lua socket bridge, generated for one local PokéGenesis session.
-- It only exposes frame, input and savestate operations; no memory API calls.
local HOST = "127.0.0.1"
local PORT = __PORT__
local FRAME_PATH = __FRAME_PATH__
local STATE_PATH = __STATE_PATH__
local PROTOCOL_VERSION = 1

local client, connect_error = socket.connect(HOST, PORT)
if not client then
    error("PokéGenesis bridge could not connect: " .. tostring(connect_error))
end

local alive = true
local pending = nil
local input_buffer = ""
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
        local verb, a, b = command:match("^(%S+)%s*(%S*)%s*(%S*)")
        if verb == "STEP" then
            local mask, count = tonumber(a), tonumber(b)
            if pending or not mask or not count or mask < 0 or mask > 1023 or count < 1 or count > 60000 then
                send_line("ERROR\tBAD_STEP")
            else
                emu:setKeys(mask)
                local start_frame = emu:currentFrame()
                pending = { kind = "STEP", start_frame = start_frame, target = start_frame + count }
            end
        elseif verb == "CAPTURE" then
            if pending then send_line("ERROR\tBUSY")
            else pending = { kind = "CAPTURE", target = emu:currentFrame() } end
        elseif verb == "RESET" then
            emu:setKeys(0)
            emu:reset()
            send_line(string.format("OK\tRESET\t%d", emu:currentFrame()))
        elseif verb == "SAVE" then
            emu:setKeys(0)
            local ok = emu:saveStateFile(STATE_PATH)
            if ok then
                local capture_ok = pcall(function() emu:screenshot(FRAME_PATH) end)
                ok = capture_ok
            end
            send_line(string.format("%s\tSAVE\t%d", ok and "OK" or "ERROR", emu:currentFrame()))
        elseif verb == "RESTORE" then
            emu:setKeys(0)
            local ok = emu:loadStateFile(STATE_PATH)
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
    if pending and emu:currentFrame() >= pending.target then
        local operation = pending.kind
        local start_frame = pending.start_frame or emu:currentFrame()
        pending = nil
        emu:setKeys(0)
        local ok, message = pcall(function() emu:screenshot(FRAME_PATH) end)
        if not ok then
            send_line("ERROR\tCAPTURE")
        else
            if operation == "STEP" then
                send_line(string.format("OK\tSTEP\t%d\t%d", start_frame, emu:currentFrame()))
            else
                send_line(string.format("OK\t%s\t%d", operation, emu:currentFrame()))
            end
        end
    end
end)
