import {useEffect} from 'react';
import {apiFetch} from '../services/api';
import {serviceWaitMilliseconds} from '../services/serviceAvailability';
import {WorkspaceIcon} from './workspaceIcon';

export function BackendHealthCheck() {
  useEffect(()=>{
    const controller=new AbortController();
    // Warm/check the configured service internally. A cold-start health failure
    // must not expose diagnostics or prevent educational navigation.
    void apiFetch('health',{signal:controller.signal},serviceWaitMilliseconds).catch(()=>{});
    return ()=>controller.abort();
  },[]);
  return null;
}

export function MaintenanceNotice({message=import.meta.env.VITE_MAINTENANCE_NOTICE}:{message?:string}) {
  const notice=message?.trim();
  return notice?<p className="launchNotice" role="status"><WorkspaceIcon name="info"/><span>{notice}</span></p>:null;
}
