# Analisi Partite — deploy su Render

Web app con data, squadra casa e squadra ospite. Il pulsante di analisi identifica la partita e recupera i dati disponibili da FotMob, DirettaGoal e dall'archivio pubblico dei risultati.

## Pubblicazione

1. Apri Render e accedi.
2. Seleziona **New → Blueprint**.
3. Collega questo repository GitHub.
4. Render leggerà `render.yaml`, installerà `gunicorn` e avvierà il servizio.
5. Quando il deploy termina, apri l'URL Render assegnato.
6. Verifica `/api/health`: deve restituire uno stato JSON con `"status":"ok"`.

Il piano gratuito di Render può sospendere il servizio dopo inattività; la prima richiesta successiva può quindi essere lenta.

## Struttura del repository

- `app.py`: bootstrap WSGI che carica il backend compresso.
- `_backend.py.gz.b64.00` e seguenti: backend Python compresso in parti testuali.
- `index.html.gz.b64.00` e seguenti: interfaccia web compressa in parti testuali.
- `test_app.py`: test automatici.
- `requirements.txt`, `Procfile`, `render.yaml`: configurazione hosting.

## Fonti e limiti

FotMob è interrogato tramite un endpoint pubblico non ufficiale e può restituire 403/404/429. DirettaGoal viene usato per confermare il calendario e, se pubblicata, la forma recente. L'archivio pubblico può fornire risultati e tiri per i cinque campionati principali. I dati xG, quote, infortuni e formazioni non vengono inventati: se non sono disponibili, restano assenti e vengono segnalati.

Se nessuna fonte conferma la partita, oppure non si trova uno storico sufficiente per entrambe le squadre, l'app non produce un pronostico.

## Test locali

```bash
python -m pip install -r requirements.txt
python -m unittest -v
```

I test automatici coprono parsing, corrispondenza esatta, alias dei nomi, rifiuto di partite ambigue, API e fallback. Le risposte dei provider sono simulate nei test: non equivalgono a una verifica live dei servizi esterni.

## Avvio locale

```bash
python app.py
```

Poi apri `http://127.0.0.1:8000`.
