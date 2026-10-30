/**
 * Mounts the Hebrew RTL recruitment UI.
 */

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './view/styles/globalTheme.css'
import App from './controller/pageRouter.controller.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
