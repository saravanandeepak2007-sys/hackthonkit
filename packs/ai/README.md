## Local Ollama question and answer

Use assistant_reply.reply(model, question) with a preloaded local-only model you have approved and have rights to use. Disable cloud features in the runtime and verify offline operation first. Maximum 1000 input characters and 128 predicted tokens. Keep private data out of prompts. Treat output as untrusted text. Do not execute it. Surface provider failure explicitly.

Use examples/ai.json for synthetic settings and contracts/ai.schema.json for the result contract. Evidence covers a simulated provider only.
