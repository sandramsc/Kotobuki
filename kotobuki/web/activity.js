/* Discord Activity bridge. App session lives only in this page's memory. */
(function () {
  const cfg = window.KOTOBUKI_CONFIG || {};
  if (!cfg.activity || cfg.demo) return;
  let sdkPromise, session;
  const request = {"X-Kotobuki-Request":"1","Content-Type":"application/json"};
  async function getSdk() {
    if (!new URLSearchParams(location.search).has("frame_id")) {
      throw new Error("Open Kotobuki using its Discord Activity button.");
    }
    if (!sdkPromise) {
      sdkPromise = (async () => {
        await new Promise((resolve,reject) => {
          const script = document.createElement('script');
          script.src = '/discord-sdk.js';
          script.onload = resolve;
          script.onerror = () => reject(new Error("Activity SDK unavailable. Contact the campaign team."));
          document.head.appendChild(script);
        });
        const sdk = new window.KotobukiSDK.DiscordSDK(cfg.client_id);
        await Promise.race([sdk.ready(), new Promise((_,reject) =>
          setTimeout(() => reject(new Error("Discord connection timed out. Reopen the Activity.")),15000))]);
        return sdk;
      })().catch(error => {sdkPromise = null; throw error;});
    }
    return sdkPromise;
  }
  async function json(response) {
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(typeof body.detail === 'string' ? body.detail : "Discord sign-in failed. Try again.");
    }
    return response.json();
  }
  window.KotobukiActivity = {
    headers() {return session ? {Authorization:"Bearer "+session} : {};},
    clear() {session = undefined;},
    async signIn() {
      const sdk = await getSdk();
      const {state} = await json(await fetch('/api/activity/start',{method:'POST',headers:request}));
      const {code} = await sdk.commands.authorize({
        client_id:cfg.client_id, response_type:'code', state,
        prompt:'none', scope:['identify','guilds.members.read']
      });
      const result = await json(await fetch('/api/activity/exchange',{
        method:'POST',headers:request,body:JSON.stringify({code,state})
      }));
      try {
        await sdk.commands.authenticate({access_token:result.access_token});
        session = result.session;
      } catch(error) {
        await fetch('/api/logout',{method:'POST',headers:{...request,Authorization:'Bearer '+result.session}}).catch(()=>{});
        throw error;
      }
    },
    async openDiscordMessage(url) {
      if (!/^https:\/\/discord\.com\/channels\/\d+\/\d+\/\d+$/.test(url)) {
        throw new Error("Invalid Discord conversation link.");
      }
      const sdk = await getSdk();
      const result = await sdk.commands.openExternalLink({url});
      return result?.opened;
    },
    avatar(url) {
      return url.startsWith('https://cdn.discordapp.com/') ? '/discord-cdn/'+url.slice('https://cdn.discordapp.com/'.length) : '';
    }
  };
  // Establish the SDK handshake while the countdown runs; no OAuth consent
  // or user profiling is required before the new year.
  if (new URLSearchParams(location.search).has('frame_id')) getSdk().catch(()=>{});
})();
