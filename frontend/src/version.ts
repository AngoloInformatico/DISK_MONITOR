/**
 * Centralized version & copyright constants propagated from root `version.json`.
 * Any current or future frontend component can import from `./version`.
 */
export interface CopyrightLink {
  label: string;
  url: string;
}

export interface CopyrightInfo {
  author: string;
  year: number;
  notice: string;
  links: CopyrightLink[];
}

declare const __APP_VERSION__: string;
declare const __APP_NAME__: string;
declare const __APP_COPYRIGHT__: CopyrightInfo;

export const APP_VERSION: string = __APP_VERSION__;
export const APP_NAME: string = __APP_NAME__;
export const APP_COPYRIGHT: CopyrightInfo = __APP_COPYRIGHT__;
