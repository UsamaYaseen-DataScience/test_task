import 'dotenv/config';
import http from 'http';
import { generateText, tool } from 'ai';
import { createOpenAI } from '@ai-sdk/openai';
import { z } from 'zod';

// Configure OpenAI provider for the AI SDK.
const openai = createOpenAI({
  apiKey: process.env.OPENAI_API_KEY,
});

const MODEL = process.env.OPENAI_MODEL || 'gpt-4o-mini';

/**
 * Minimal Node.js HTTP server using the Vercel AI SDK (v5) to back the Python Agent.
 *
 * POST /chat
 * Body: { messages: [...], tools: [...] }
 * Response: { type: "message", content: string }
 *        or { type: "tool_call", tool_name: string, arguments: object }
 */
const server = http.createServer(async (req, res) => {
  // Health check endpoint
  if (req.method === 'GET' && req.url === '/health') {
    res.statusCode = 200;
    res.setHeader('Content-Type', 'application/json');
    res.end(JSON.stringify({ status: 'ok', service: 'vercel-ai-sdk' }));
    return;
  }

  // Main chat endpoint
  if (req.method === 'POST' && req.url === '/chat') {
    let body = '';
    req.on('data', (chunk) => {
      body += chunk;
    });

    req.on('end', async () => {
      try {
        const parsed = JSON.parse(body || '{}');
        const messages = parsed.messages || [];
        const tools = parsed.tools || [];

        // Map incoming tool definitions to AI SDK v5 "tools" shape using tool() helper
        const toolMap = {};
        for (const t of tools) {
          if (!t?.name || !t?.input_schema) {
            console.warn(`Skipping tool: missing name or input_schema`, JSON.stringify(t, null, 2));
            continue;
          }
          
          // Log what we received
          console.log(`Processing tool: ${t.name}`);
          console.log(`Raw input_schema:`, JSON.stringify(t.input_schema, null, 2));
          
          // Deep clone and validate the schema
          let schema;
          try {
            schema = JSON.parse(JSON.stringify(t.input_schema));
          } catch (e) {
            console.error(`Tool ${t.name}: failed to clone schema:`, e);
            continue;
          }
          
          // Ensure schema is a valid object
          if (!schema || typeof schema !== 'object' || Array.isArray(schema)) {
            console.error(`Tool ${t.name}: invalid schema type:`, typeof schema, schema);
            continue;
          }
          
          // Extract properties and required fields
          const properties = schema.properties || {};
          const required = schema.required || [];
          
          // Convert JSON Schema to Zod schema for AI SDK v5
          // Build Zod object schema from properties
          const zodShape = {};
          for (const [propName, propDef] of Object.entries(properties)) {
            if (!propDef || typeof propDef !== 'object') {
              console.warn(`Tool ${t.name}: skipping invalid property ${propName}`);
              continue;
            }
            
            const isRequired = Array.isArray(required) && required.includes(propName);
            let zodField;
            
            // Handle different JSON Schema types
            const propType = propDef.type;
            if (propType === 'string') {
              zodField = z.string();
            } else if (propType === 'number' || propType === 'integer') {
              zodField = z.number();
            } else if (propType === 'boolean') {
              zodField = z.boolean();
            } else if (propType === 'array') {
              zodField = z.array(z.any());
            } else if (propType === 'object') {
              zodField = z.object({});
            } else {
              zodField = z.any();
            }
            
            // Add description if present
            if (propDef.description && typeof propDef.description === 'string') {
              zodField = zodField.describe(propDef.description);
            }
            
            // Make optional if not required
            if (!isRequired) {
              zodField = zodField.optional();
            }
            
            zodShape[propName] = zodField;
          }
          
          // Ensure we have at least one property
          if (Object.keys(zodShape).length === 0) {
            console.warn(`Tool ${t.name}: no valid properties, creating empty object schema`);
            zodShape._placeholder = z.string().optional();
          }
          
          // Create Zod schema - ensure it's a proper object
          const zodSchema = z.object(zodShape);
          
          console.log(`Created Zod schema for ${t.name} with properties:`, Object.keys(zodShape));
          
          // Use AI SDK v5 tool() helper with inputSchema (not parameters)
          toolMap[t.name] = tool({
            description: t.description || '',
            inputSchema: zodSchema,
          });
          
          console.log(`Created tool: ${t.name}`);
        }
        
        console.log(`Final toolMap keys:`, Object.keys(toolMap));

        // Use generateText with tools (standard AI SDK v5 API)
        const result = await generateText({
          model: openai(MODEL),
          messages,
          tools: toolMap,
        });

        res.setHeader('Content-Type', 'application/json');

        // Log the full result structure for debugging
        console.log('generateText result structure:', {
          hasToolCalls: !!result.toolCalls,
          toolCallsLength: result.toolCalls?.length || 0,
          firstToolCall: result.toolCalls?.[0] ? {
            toolName: result.toolCalls[0].toolName,
            keys: Object.keys(result.toolCalls[0]),
          } : null,
          hasText: !!result.text,
        });

        // Check if the model wants to call a tool
        if (result.toolCalls && result.toolCalls.length > 0) {
          const tc = result.toolCalls[0];
          // AI SDK v5 tool calls: check for 'input' property (parsed) or 'args'
          const toolInput = tc.input !== undefined ? tc.input : (tc.args || {});
          
          console.log(`Tool call details:`, {
            toolName: tc.toolName,
            toolCallId: tc.toolCallId,
            input: toolInput,
            allKeys: Object.keys(tc),
          });
          
          // Include usage and finish reason for better observability
          res.end(
            JSON.stringify({
              type: 'tool_call',
              tool_name: tc.toolName,
              arguments: toolInput,
              usage: result.usage ? {
                promptTokens: result.usage.promptTokens,
                completionTokens: result.usage.completionTokens,
                totalTokens: result.usage.totalTokens,
              } : undefined,
              finishReason: result.finishReason,
            }),
          );
        } else {
          // Include usage and finish reason for better observability
          res.end(
            JSON.stringify({
              type: 'message',
              content: result.text || '',
              usage: result.usage ? {
                promptTokens: result.usage.promptTokens,
                completionTokens: result.usage.completionTokens,
                totalTokens: result.usage.totalTokens,
              } : undefined,
              finishReason: result.finishReason,
            }),
          );
        }
      } catch (err) {
        console.error('Vercel AI service error:', err);
        res.statusCode = 500;
        res.setHeader('Content-Type', 'application/json');
        res.end(JSON.stringify({ error: 'Internal error in Vercel AI service', details: err.message }));
      }
    });

    return;
  }

  // 404 for other routes
  res.statusCode = 404;
  res.setHeader('Content-Type', 'application/json');
  res.end(JSON.stringify({ error: 'Not found', available_endpoints: ['POST /chat', 'GET /health'] }));
});

const PORT = process.env.PORT || 8787;
server.listen(PORT, () => {
  console.log(`Vercel AI SDK service listening on http://localhost:${PORT}/chat`);
});


