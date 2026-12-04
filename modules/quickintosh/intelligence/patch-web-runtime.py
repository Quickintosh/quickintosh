"""Pinned compatibility patch for ChatGPT's temporary-chat introduction only."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
anchor='async prepareChatSurface(e,t,n){'
assert s.count(anchor)==1,'Pinned upstream prepareChatSurface changed'
# Handle only the identified introduction, never arbitrary confirmation dialogs.
helper='''async dismissTemporaryChatIntro(page){if(!this.config.useTemporaryChats)return;const panel=page.getByRole("dialog").filter({hasText:/Temporary chat|Conversa temporária|Chat temporal/i});try{await panel.waitFor({state:"visible",timeout:2500})}catch{return}if(await panel.count()!==1)return;const button=panel.getByRole("button",{name:/^(Continue|Continuar)$/i,exact:true});if(await button.count()===1&&await button.isVisible()){await button.click({timeout:5000});await panel.waitFor({state:"hidden",timeout:5000})}}'''
s=s.replace(anchor,helper+anchor)
needle='await t?.("composer-ready"),await Gt(e)'
assert s.count(needle)==1,'Pinned upstream composer checkpoint changed'
s=s.replace(needle,'await t?.("composer-ready"),await this.dismissTemporaryChatIntro(e),await Gt(e)')
p.write_text(s)
# December picker splits family (checked radio row) from an effort-only live region.
# Keep exact checked-family and numeric-effort checks; accept the new announcement
# only when its ordinal/count match the actual slider bounds.
s=p.read_text()
needle='if(s&&c&&c.value===c.min+r&&Cs(l,t,n))return;'
assert s.count(needle)==1,'Pinned upstream model assertion changed'
replacement='''if(s&&c&&c.value===c.min+r&&(Cs(l,t,n)||l.some(text=>{const match=String(text).trim().match(/^(Instant|Medium|High|Extra High|Pro),\\s*(\\d+) of (\\d+)\\.?$/i);return match&&match[1].toLowerCase()===({low:"instant",medium:"medium",high:"high",xhigh:"extra high",max:"pro"})[n]&&Number(match[2])===c.value-c.min+1&&Number(match[3])===c.max-c.min+1})))return;'''
s=s.replace(needle,replacement);p.write_text(s)
# Recover a transient initial page load once, before any user prompt is attached.
s=p.read_text();needle='let o=await this.activeComposer(e,30000,n);return Ke(n),await t?.("composer-ready")'
assert s.count(needle)==1,'Pinned upstream initial composer call changed'
helper='''async initialComposer(page,signal){const verify=async()=>{const path=process.env.QUICKINTOSH_WEB_VERIFICATION_HELPER;if(path){const module=await import(path);if(!page.__quickintoshVerificationWatched){page.__quickintoshVerificationWatched=true;module.watchSecurityChecks(page,signal)}return module.manualVerification(page,signal)}return false};await verify();try{return await this.activeComposer(page,15000,signal)}catch(error){if(signal?.aborted)throw error;const security=page.locator('iframe[src*="challenges.cloudflare.com"]');if(await security.count()){if(!await verify())throw error;return await this.activeComposer(page,15000,signal)}await page.reload({waitUntil:"domcontentloaded",timeout:15000});return await this.activeComposer(page,15000,signal)}}'''
s=s.replace('async prepareChatSurface(e,t,n){',helper+'async prepareChatSurface(e,t,n){').replace(needle,'let o=await this.initialComposer(e,n);return Ke(n),await t?.("composer-ready")');p.write_text(s)
