import {useEffect,useState} from 'react';

const CONTRACT='3tnu38UxLbdz5y9sZrBeWTSDZYMRqDjpfkucV4VPpump';
const TWITTER='https://x.com/immortal_qrat';
const GITHUB='https://github.com/quantum-immortal-rat/Quantum-immortal-rat';

export default function ProjectLinks(){
 const [copied,setCopied]=useState(false),[copyError,setCopyError]=useState('');
 useEffect(()=>{if(!copied)return;const timer=setTimeout(()=>setCopied(false),2500);return()=>clearTimeout(timer);},[copied]);
 async function copyAddress(){
  try{await navigator.clipboard.writeText(CONTRACT);setCopied(true);setCopyError('');}
  catch{setCopyError('Select the address above to copy it.');}
 }
 return <nav className="project-links" aria-label="Project links and contract address">
  <a className="project-social" href={TWITTER} target="_blank" rel="noopener noreferrer" aria-label="Twitter / X: @immortal_qrat">
   <svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true"><path d="M18.9 2H22l-6.8 7.8L23.2 22h-6.3L12 14.5 5.4 22H2.2l7.3-8.5L1.8 2h6.5l4.5 6.8L18.9 2Zm-1.1 18h1.7L7.4 3.9H5.6L17.8 20Z"/></svg>
   Twitter / X
  </a>
  <a className="project-social" href={GITHUB} target="_blank" rel="noopener noreferrer">
   <svg viewBox="0 0 24 24" width="19" height="19" fill="currentColor" aria-hidden="true"><path d="M12 .8a11.2 11.2 0 0 0-3.54 21.83c.56.1.76-.24.76-.54v-2.08c-3.12.68-3.78-1.32-3.78-1.32-.51-1.3-1.25-1.65-1.25-1.65-1.02-.7.08-.69.08-.69 1.13.08 1.73 1.16 1.73 1.16 1 1.72 2.62 1.22 3.26.93.1-.73.39-1.22.71-1.5-2.49-.28-5.1-1.25-5.1-5.54 0-1.22.44-2.22 1.15-3-.12-.29-.5-1.42.11-2.96 0 0 .94-.3 3.08 1.15a10.7 10.7 0 0 1 5.6 0c2.14-1.45 3.08-1.15 3.08-1.15.61 1.54.23 2.67.11 2.95.72.8 1.15 1.79 1.15 3.01 0 4.3-2.62 5.25-5.12 5.53.4.35.76 1.03.76 2.08v3.08c0 .3.2.65.77.54A11.2 11.2 0 0 0 12 .8Z"/></svg>
   GitHub
  </a>
  <div className="project-contract">
   <span className="contract-label">SOLANA CA</span>
   <a className="contract-address" href={'https://solscan.io/token/'+CONTRACT} target="_blank" rel="noopener noreferrer" aria-label={'View Solana contract '+CONTRACT+' on Solscan'}>{CONTRACT}</a>
   <button className="contract-copy" type="button" onClick={copyAddress} aria-label="Copy contract address">{copied?'Copied':'Copy'}</button>
  </div>
  <span className={copyError?'contract-copy-error':'project-link-status'} role="status">{copyError||(copied?'Contract address copied.':'')}</span>
 </nav>;
}
