// Use upstream's portable native runtime, never its macOS-only launchd service.
import {join} from 'node:path';
const root=process.env.QUICKINTOSH_WEB_SOURCE!;
const {loadConfig,getConfigDir}=await import(root+'/src/config.ts');
const {connectTunnel,stopTunnel,waitForTunnelReady,tunnelStatus}=await import(root+'/src/tunnel.ts');
// Keep tunnel-client's runtime inventory separate from other developer tools.
process.env.XDG_CONFIG_HOME=join(getConfigDir(),'tunnel-config');
process.env.XDG_STATE_HOME=join(getConfigDir(),'tunnel-state');
let phase='configuration';
try{
 const config=loadConfig(),action=process.argv[2];
 if(action==='start'){phase='connection';connectTunnel(config);phase='readiness';const status=await waitForTunnelReady(config,30000);if(!status.ok)throw Error('not_ready');console.log(JSON.stringify({ready:true}))}
 else if(action==='stop'){stopTunnel(config);console.log(JSON.stringify({ready:false}))}
 else if(action==='status'){const value=tunnelStatus(config);console.log(JSON.stringify({ready:value.ok}))}
 else throw Error('invalid_action');
}catch(error){const message=String(error?.message || '');const code=/401|unauthorized|invalid.*key/i.test(message)?'invalid_runtime_key':/403|forbidden|permission/i.test(message)?'runtime_key_permissions':/tunnel.*not.*found|404/i.test(message)?'tunnel_not_found':/tunnel_[a-f0-9]|tunnel.id/i.test(message)?'invalid_tunnel_id':'tunnel_connection_failed';console.log(JSON.stringify({ready:false,error:code,phase}));process.exitCode=1}
