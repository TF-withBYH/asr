# AUTOSAR SWS 문서 인덱스

파일명 기준으로 스택별 분류한 문서 목록입니다. (총 110개)

## COM_Stack (39)
통신 스택. 버스별 하위 폴더로 구분.

| 하위 폴더 | 문서 |
|---|---|
| (root) | COM, COMManager, PDURouter, IPDUMultiplexer, LargeDataCOM, CommunicationStackTypes, BusMirroring |
| CAN (4) | CANInterface, CANStateManager, CANTransportLayer, TTCANInterface |
| LIN (2) | LINInterface, LINStateManager |
| FlexRay (4) | FlexRayInterface, FlexRayARTransportLayer, FlexRayISOTransportLayer, FlexRayStateManager |
| Ethernet (5) | EthernetInterface, EthernetStateManager, SocketAdaptor, TcpIp, ServiceDiscovery |
| SOMEIP (1) | SOMEIPTransportProtocol |
| J1939 (2) | SAEJ1939RequestManager, SAEJ1939TransportLayer |
| Network_Management (6) | CANNetworkManagement, FlexRayNetworkManagement, LINNetworkManagement, NetworkManagementInterface, UDPNetworkManagement, SAEJ1939NetworkManagement |
| Transformer (4) | TransformerGeneral(ASWS), COMBasedTransformer, E2ETransformer, SOMEIPTransformer |
| V2X (4) | V2XBasicTransport, V2XFacilities, V2XGeoNetworking, V2XManagement |

## Diagnostics_Stack (5)
DiagnosticCommunicationManager, DiagnosticEventManager, DiagnosticLogAndTrace, DiagnosticOverIP, SAEJ1939DiagnosticCommunicationManager

## Crypto_Stack (5)
CryptoDriver, CryptoInterface, CryptoServiceManager, KeyManager, SecureOnboardCommunication

## Memory_Stack (4)
NVRAMManager, MemoryAbstractionInterface, EEPROMAbstraction, FlashEEPROMEmulation

## MCAL (24)
ADCDriver, CANDriver, CANTransceiverDriver, DIODriver, EEPROMDriver, EthernetDriver, EthernetSwitchDriver, EthernetTransceiverDriver, FlashDriver, FlexRayDriver, FlexRayTransceiverDriver, GPTDriver, ICUDriver, LINDriver, LINTransceiverDriver, MCUDriver, OCUDriver, PortDriver, PWMDriver, SPIHandlerDriver, TTCANDriver, WatchdogDriver, WirelessEthernetDriver, WirelessEthernetTransceiverDriver

## ECU_Abstraction (2)
IOHardwareAbstraction, WatchdogInterface

## Services (10)
BSWModeManager, ECUStateManager, DefaultErrorTracer, FunctionInhibitionManager, WatchdogManager, XCP, CoreTest, FlashTest, RAMTest, HWTestManager

## OS_RTE (3)
OS, RTE, ClassicPlatformARTI

## Libraries (8)
BFXLibrary, CRCLibrary, E2ELibrary, EFXLibrary, IFLLibrary, IFXLibrary, MFLLibrary, MFXLibrary

## Time_Sync (5)
TimeService, SynchronizedTimeBaseManager, TimeSyncOverCAN, TimeSyncOverEthernet, TimeSyncOverFlexRay

## General (5)
BSWGeneral, CompilerAbstraction, MemoryMapping, PlatformTypes, StandardTypes
