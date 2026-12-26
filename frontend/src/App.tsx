import { ChatWidget } from '@/chatbot/ChatWidget';
import { AIEMSHomepage } from '@/homepage/AIEMSHomepage';

/**
 * Combines the demo host page (`src/homepage/`) with the main project (`src/chatbot/`).
 * To embed AURA on another site, copy `src/chatbot/` and mount `<ChatWidget />`.
 */
export function App() {
  return (
    <>
      <AIEMSHomepage />
      <ChatWidget />
    </>
  );
}

export default App;
