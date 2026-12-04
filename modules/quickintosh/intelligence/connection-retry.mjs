// Retry only a connection handshake, never replay a message or tool action.
export async function connectWithRecovery(connect,{signal,retryable=()=>true}={}){
 for(let attempt=0;attempt<2;attempt++)try{return await connect()}catch(error){if(signal?.aborted || attempt || error?.name==='AbortError' || !retryable(error))throw error}
}
