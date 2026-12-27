"use client";
import { useState } from "react";

export default function Home() {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [messages, setMessages] = useState<{role: string; text: string}[]>([]);
  const [apiKey, setApiKey] = useState("");


  function pick(f?: File) {
    if (!f) return;
    setFile(f);
    setOpen(false);
  }

  async function send() {
  if (!text.trim()) return;
  if (!apiKey || !file) return alert("Add your API key and a file first.");

  const form = new FormData();
  form.append("question", text);
  form.append("api_key", apiKey);
  form.append("file", file);

  setMessages((m) => [...m, { role: "user", text }]);
  setText("");

  try {
    const res = await fetch("http://localhost:8000/query", { method: "POST", body: form });
    const data = await res.json();
    setMessages((m) => [...m, { role: "bot", text: data.answer ?? data.detail }]);
  } catch {
    setMessages((m) => [...m, { role: "bot", text: "Error. Check the backend terminal." }]);
  }
}

  return (
    <>
      <main className="flex-1 w-full mx-auto p-6 space-y-6">
        <div className="text-center bg-amber-400 py-6 rounded-xl space-y-2">
          <h1 className="text-4xl font-bold">DOCUANT</h1>
          <p>One stop for all your documentation needs.</p>
        </div>

        <div>
          <h2 className="text-2xl font-semibold">Information</h2>
          <p>DOCUANT was created to help people with their documents where it can simplify, convert and even teach or inform about the document given.</p>
        </div>

        <div>
          <h2 className="text-2xl font-semibold">How It Works</h2>
          <p>DOCUANT uses AI to analyze and understand your documents, making it easy to find information and create new content. So its really easy to use it!</p>
          <h3 className="font-semibold mt-2">Just upload your documents below and wait for the reply</h3>
          <p>Dont forget to paste your Gemini API key below!</p>
        </div>

        <input
      type="password"
      value={apiKey}
      onChange={(e) => setApiKey(e.target.value)}
      placeholder="Paste your Gemini API key (Gemini 3.5 Flash-lite)"
      className="w-full border rounded-full px-4 py-2 mb-3"
                />

        <div className="border rounded-xl p-4">
          <div className="h-80 overflow-y-auto space-y-2">
            {messages.map((m, i) => (
              <p key={i} className={`w-fit max-w-[80%] break-words whitespace-pre-wrap rounded-2xl px-3 py-2 ${m.role === "user" ? "ml-auto bg-blue-600 text-white" : "bg-gray-200 text-black"}`}>
                {m.text}
              </p>
            ))}
          </div>

          {file && <p className="text-sm py-2">📄 {file.name}</p>}

          <div className="flex gap-2 pt-2 border-t">
            <button onClick={() => setOpen(true)} className="border rounded-full px-4">Upload</button>
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              className="flex-1 min-w-0 border rounded-full px-3 py-2"
              placeholder="Ask about your document..."
            />
            <button onClick={send} className="border rounded-full px-4">Send</button>
          </div>
        </div>

        <h3 className="text-center font-semibold">Enjoy DOCUANT!</h3>
      </main>

      <footer className="border-t p-4 text-center  bg-amber-400 py-6 rounded-xl space-y-6">© 2026 DOCUANT</footer>

      {open && (
        <div onClick={() => setOpen(false)} className="fixed inset-0 bg-black/50 flex items-center justify-center p-4">
          <label
            onClick={(e) => e.stopPropagation()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              pick(e.dataTransfer.files[0]);
            }}
            className="w-full max-w-md bg-white text-black border-2 border-dashed rounded-xl p-12 text-center cursor-pointer"
          >
            Drag your file here, or click to browse
            <input type="file" accept=".pdf,.docx,.pptx, .xlsx" hidden onChange={(e) => pick(e.target.files?.[0])} />
          </label>
        </div>
      )}
    </>
  );
}