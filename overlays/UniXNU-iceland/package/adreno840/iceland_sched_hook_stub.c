/*
 * Adreno740's NativeAdrenoPublish.cpp calls the sheng scheduler hook
 * sheng_sched_note_gpu_client_thread() as a weak import.  The iceland device
 * repository uses its own scheduler mechanism (AGXAccelerator / icesched_gpu)
 * and does not apply UniXNU-sheng's sheng-edge-prime-cpu.patch, so provide a
 * no-op definition to satisfy the XNU kernel static link.
 */
void sheng_sched_note_gpu_client_thread(void)
{
}