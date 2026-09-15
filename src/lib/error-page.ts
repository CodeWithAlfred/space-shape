export function renderErrorPage(): string {
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>This page didn't load</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <style>
      * { box-sizing: border-box; }
      body { font: 15px/1.5 system-ui, -apple-system, sans-serif; background: #f5f5f7; color: #1d1d1f; display: grid; place-items: center; min-height: 100vh; margin: 0; padding: 1.5rem; }
      .card { position: relative; overflow: hidden; max-width: 36rem; width: 100%; text-align: center; padding: 3rem 2rem; background: #fff; border: 1px solid rgba(29,29,31,.12); border-radius: .5rem; box-shadow: 0 18px 50px -32px rgba(29,29,31,.45); }
      .card::before { content: ''; position: absolute; inset: 0 0 auto; height: 4px; background: #007aff; }
      .icon { width: 3rem; height: 3rem; margin: 0 auto 1rem; border-radius: 50%; display: grid; place-items: center; background: rgba(0,122,255,.1); color: #007aff; font-size: 1.2rem; font-weight: 700; }
      h1 { font-size: 1.5rem; margin: 0 0 0.5rem; }
      p { color: #717171; margin: 0 auto 1.5rem; max-width: 28rem; }
      .actions { display: flex; gap: 0.5rem; justify-content: center; flex-wrap: wrap; }
      a, button { padding: 0.5rem 1rem; border-radius: 0.375rem; font: inherit; cursor: pointer; text-decoration: none; border: 1px solid transparent; }
      .primary { background: #007aff; color: #fff; }
      .secondary { background: #fff; color: #1d1d1f; border-color: rgba(29,29,31,.16); }
    </style>
  </head>
  <body>
    <div class="card">
      <div class="icon">!</div>
      <h1>We hit an unexpected problem</h1>
      <p>Your information is safe. Try loading this page again, or return home and continue browsing.</p>
      <div class="actions">
        <button class="primary" onclick="location.reload()">Try again</button>
        <a class="secondary" href="/">Go home</a>
      </div>
    </div>
  </body>
</html>`;
}
