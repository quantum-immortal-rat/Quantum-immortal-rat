"""Masked local IBM setup. No credentials are sent to chat or bundled assets."""
from pathlib import Path
import re
import threading
import tkinter as tk
from tkinter import ttk
import requests
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
CRN=dotenv_values(ROOT/'.env').get('IMMORTAL_IBM_INSTANCE','')


def main():
    root=tk.Tk();root.title('IMMORTAL RAT - IBM API setup');root.geometry('660x400')
    panel=ttk.Frame(root,padding=25);panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='Connect IBM Quantum',font=('Segoe UI',19,'bold')).pack(anchor='w')
    ttk.Label(panel,text='Enter your IBM Cloud API key here, not in chat. It will be verified with IBM\nand saved only in this project\'s ignored server .env file.',wraplength=600).pack(anchor='w',pady=15)
    ttk.Label(panel,text='IBM API key (masked)').pack(anchor='w')
    entry=ttk.Entry(panel,show='*',font=('Segoe UI',12));entry.pack(fill='x',pady=8)
    ttk.Label(panel,text='Instance: your verified open-instance / us-east.\nThis step reads job status only. It does not submit a paid job.',wraplength=600).pack(anchor='w',pady=12)
    state=tk.StringVar(value='Waiting for your key. Yesterday\'s key was not saved.')
    ttk.Label(panel,textvariable=state,wraplength=600).pack(anchor='w',pady=10)
    def run():
        key=entry.get().strip()
        if len(key)<20 or not re.fullmatch(r'[A-Za-z0-9_-]+',key):state.set('Enter a valid IBM Cloud API key.');return
        button.configure(state='disabled');state.set('Verifying access with IBM...')
        def verify():
            try:
                token=requests.post('https://iam.cloud.ibm.com/identity/token',data={'grant_type':'urn:ibm:params:oauth:grant-type:apikey','apikey':key},timeout=20)
                token.raise_for_status();access=token.json()['access_token']
                response=requests.get('https://quantum.cloud.ibm.com/api/v1/jobs',params={'limit':1},headers={'Authorization':'Bearer '+access,'Service-CRN':CRN,'IBM-API-Version':'2024-01-01'},timeout=20)
                response.raise_for_status()
                path=ROOT/'.env';content=path.read_text(encoding='utf-8')
                for name,value in {'IMMORTAL_IBM_API_KEY':key,'IMMORTAL_IBM_INSTANCE':CRN,'IMMORTAL_IBM_PLAN':'open'}.items():
                    pattern=r'^'+name+r'=.*$'
                    content=re.sub(pattern,name+'='+value,content,flags=re.M) if re.search(pattern,content,re.M) else content+'\n'+name+'='+value+'\n'
                path.write_text(content,encoding='utf-8')
                root.after(0,lambda:(entry.delete(0,'end'),state.set('Connected to IBM. Server settings saved privately. You can close this window.')))
            except Exception as error:
                kind=type(error).__name__
                root.after(0,lambda:(state.set('Connection failed ('+kind+'). Check the key and instance access.'),button.configure(state='normal')))
        threading.Thread(target=verify,daemon=True).start()
    button=ttk.Button(panel,text='Verify and save server settings',command=run);button.pack(anchor='w',pady=6)
    root.mainloop()


if __name__=='__main__':main()
