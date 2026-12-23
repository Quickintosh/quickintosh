.pragma library

// How each kind of provider differs. For every format:
//   url, headers, body      the request; `messages` are the conversation's own, `tools` those of AiToolSchema or null
//   prefix, read, toolStop  the streamed reply: what starts a line with an event, how an event adds to the reply,
//                           and the reason to stop that asks for the collected calls to be run
//   results                 the messages that hand the output of tools back
//   question, answer        a short request without a stream

function openaiMessage(message) {
    if (message.nativeToolCalls) {
        return {
            role: "assistant",
            content: message.content || null,
            tool_calls: message.nativeToolCalls.map(call => ({ id: call.id, type: "function", function: { name: call.name, arguments: JSON.stringify(call.args) } }))
        }
    }
    if (message.nativeToolCallId !== undefined) return { role: "tool", tool_call_id: message.nativeToolCallId, content: message.content }
    return { role: message.role, content: message.content }
}

function anthropicMessage(message) {
    if (message.nativeToolCalls) {
        const calls = message.nativeToolCalls.map(call => ({ type: "tool_use", id: call.id, name: call.name, input: call.args }))
        return { role: "assistant", content: message.content ? [{ type: "text", text: message.content }].concat(calls) : calls }
    }
    return { role: message.role, content: message.nativeToolResults || message.content }
}

function geminiMessage(message) {
    if (message.nativeToolCalls) {
        const calls = message.nativeToolCalls.map(call => ({ functionCall: { name: call.name, args: call.args } }))
        return { role: "model", parts: message.content ? [{ text: message.content }].concat(calls) : calls }
    }
    return { role: message.role === "assistant" ? "model" : "user", parts: message.nativeFunctionResponses || [{ text: message.content }] }
}

var formats = {
    anthropic: {
        url: endpoint => endpoint,
        headers: key => ({ "x-api-key": key, "anthropic-version": "2023-06-01" }),
        body: (model, system, messages, tools) => ({
            model, max_tokens: 4096, stream: true, system,
            messages: messages.map(anthropicMessage),
            tools: tools.map(tool => ({ name: tool.name, description: tool.description, input_schema: tool.parameters }))
        }),
        prefix: "data: ",
        read(event, reply) {
            const delta = event.delta
            if (event.type === "content_block_start" && event.content_block && event.content_block.type === "tool_use")
                reply.calls[event.index] = { id: event.content_block.id, name: event.content_block.name, json: "" }
            if (event.type === "content_block_delta" && delta) {
                if (delta.type === "text_delta" && delta.text) reply.text(delta.text)
                if (delta.type === "input_json_delta" && reply.calls[event.index]) reply.calls[event.index].json += delta.partial_json || ""
            }
            if (event.type === "message_delta" && delta && delta.stop_reason) reply.stop = delta.stop_reason
            if (event.type === "error" && event.error) reply.error(event.error.message)
        },
        toolStop: "tool_use",
        results: results => [{ role: "user", nativeToolResults: results.map(result => ({ type: "tool_result", tool_use_id: result.id, content: result.output })) }],
        question: (model, content) => ({ model, max_tokens: 20, messages: [{ role: "user", content }] }),
        answer: reply => reply.content[0].text
    },
    openai: {
        url: endpoint => endpoint,
        headers: key => ({ Authorization: "Bearer " + key }),
        body(model, system, messages, tools) {
            const body = { model, messages: [{ role: "system", content: system }].concat(tools ? messages.map(openaiMessage) : messages), stream: true }
            if (tools) body.tools = tools.map(tool => ({ type: "function", function: { name: tool.name, description: tool.description, parameters: tool.parameters } }))
            return body
        },
        prefix: "data: ",
        read(event, reply) {
            const choice = event.choices[0]
            const delta = choice.delta
            if (delta && delta.content) reply.text(delta.content)
            for (const part of delta && delta.tool_calls || []) {
                const call = reply.calls[part.index] = reply.calls[part.index] || { id: "", name: "", json: "" }
                if (part.id) call.id = part.id
                if (part.function && part.function.name) call.name += part.function.name
                if (part.function && part.function.arguments) call.json += part.function.arguments
            }
            if (choice.finish_reason) reply.stop = choice.finish_reason
        },
        toolStop: "tool_calls",
        results: results => results.map(result => ({ role: "tool", nativeToolCallId: result.id, content: result.output })),
        question: (model, content) => ({ model, messages: [{ role: "user", content }], max_tokens: 20 }),
        answer: reply => reply.choices[0].message.content
    },
    gemini: {
        url: (endpoint, model, key, stream) => endpoint + "/models/" + model + (stream ? ":streamGenerateContent?alt=sse&key=" : ":generateContent?key=") + key,
        headers: () => ({}),
        body: (model, system, messages, tools) => ({
            contents: messages.map(geminiMessage),
            systemInstruction: { parts: [{ text: system }] },
            tools: [{ functionDeclarations: tools }]
        }),
        prefix: "data: ",
        read(event, reply) {
            for (const part of event.candidates[0].content.parts) {
                if (part.text) reply.text(part.text)
                if (part.functionCall) reply.calls[Object.keys(reply.calls).length] = { name: part.functionCall.name, args: part.functionCall.args }
            }
        },
        toolStop: "",
        results: results => [{ role: "user", nativeFunctionResponses: results.map(result => ({ functionResponse: { name: result.name, response: { result: result.output } } })) }],
        question: (model, text) => ({ contents: [{ role: "user", parts: [{ text }] }] }),
        answer: reply => reply.candidates[0].content.parts[0].text
    },
    ollama: {
        url: endpoint => endpoint + "/api/chat",
        headers: () => ({}),
        body: (model, system, messages) => ({ model, messages: [{ role: "system", content: system }].concat(messages), stream: true }),
        prefix: "",
        read(event, reply) {
            if (event.message.content) reply.text(event.message.content)
        },
        question: (model, content) => ({ model, messages: [{ role: "user", content }], stream: false }),
        answer: reply => reply.message.content
    }
}
