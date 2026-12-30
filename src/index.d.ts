export interface ExposeOptions {
  dir?: string;
  path?: string;
  port?: number;
  cmd?: string;
  slug?: string;
  setup?: string;
  github?: string;
  update?: boolean;
  boxId?: string;
  newBox?: boolean;
  healthPath?: string;
  compact?: boolean;
  token?: string;
  endpoint?: string;
  claimFile?: string;
  saveClaim?: boolean;
}

export interface ExposeResult {
  ok: boolean;
  url: string | null;
  app_url: string | null;
  slug: string | null;
  box_id: string | null;
  expires_at: string | null;
  expiresAt: string | null;
  deployment_state: string;
  port_responding: boolean;
  detected_stack: string | null;
  public_keep_url: string | null;
  claim_file: string | null;
  failed_stage?: string;
  repair_instruction?: string;
  agent_line?: string;
}

export declare const SERVER_VERSION: string;
export declare function expose(options?: ExposeOptions): Promise<ExposeResult>;
export declare function expose(dir: string, options?: ExposeOptions): Promise<ExposeResult>;
export declare function expose(port: number, options?: ExposeOptions): Promise<ExposeResult>;
export declare function deploy(options?: ExposeOptions): Promise<ExposeResult>;
export declare function deploy(dir: string, options?: ExposeOptions): Promise<ExposeResult>;
export declare function deploy(port: number, options?: ExposeOptions): Promise<ExposeResult>;
export declare function ship(options?: ExposeOptions): Promise<ExposeResult>;
export declare function ship(dir: string, options?: ExposeOptions): Promise<ExposeResult>;
export declare function ship(port: number, options?: ExposeOptions): Promise<ExposeResult>;
export declare function packDirectoryTarGz(rootDir: string): Buffer;

export declare class BoxforComputeClient {
  constructor(opts?: { endpoint?: string; apiKey?: string; claimFile?: string });
  checkPlatformCapacity(): Promise<Record<string, unknown>>;
  sendPlatformFeedback(args?: Record<string, unknown>): Promise<Record<string, unknown>>;
  deployLocalDirectory(args?: Record<string, unknown>): Promise<Record<string, unknown>>;
  callComputeTool(name: string, args?: Record<string, unknown>): Promise<Record<string, unknown>>;
}
