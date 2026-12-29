import React from 'react';
import ReactDOM from 'react-dom/client';
import { App } from './app/App';
import { CharacterLab } from './app/CharacterLab';
import './lab.css';

const params = new URLSearchParams(window.location.search);
const isLab = params.has('lab');

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>{isLab ? <CharacterLab /> : <App />}</React.StrictMode>
);
